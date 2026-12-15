# encoding: utf-8

import gvsig

from collections import OrderedDict

from java.lang import String, Integer

from addons.AccidentRate.roadcatalog import findOwnership, checkRequirements

from addons.Arena2Importer.Arena2ImportLocator import getArena2ImportManager
from addons.Arena2Importer.integrity import Transform, TransformFactory, Rule, RuleFactory, RuleFixer
from org.gvsig.expressionevaluator import ExpressionUtils
from java.lang import StringBuilder
from org.gvsig.tools.dispose import DisposeUtils
from org.gvsig.tools.swing.api import ToolsSwingLocator
from addons.Arena2Importer.integrity.rule import RULE_MODE_IMPORTER
from addons.Arena2Importer.integrity.rule import RULE_MODE_VALIDATOR

CODERR_NUM_XXX_NO_COINCIDEN = 450
CODERR_NUM_XXX_NULOS = 451
CODERR_TOTAL_VEHICULOS_NO_COINCIDEN = 452

MAXIMUM_VALID_VEHICLE_TYPE = 31

AGRUPACIONES = {'NUM_TURISMOS' : [1,3],
     'NUM_FURGONETAS' : [2],
     'NUM_CAMIONES' : [19,20,21],
     'NUM_AUTOBUSES' : [15,16,17],
     'NUM_CICLOMOTORES' : [5],
     'NUM_MOTOCICLETAS' : [6,7],
     'NUM_BICICLETAS' : [4,30],
     'NUM_OTROS_VEHI' : [8,9,10,11,12,13,14,18,22,23,24,25,26,27],
     'NUM_VMP' : [28],
     'NUM_BICICLETASELECTRICAS' : [31],
     'NUM_DESCONOCIDOS' : [29]
     }

def getFieldNameFromTypeVehicle(value):
  if value==None:
      return None
  for fieldName,grupo in AGRUPACIONES.items():
    toAssign = value in grupo
    if toAssign:
      return fieldName
  return None

class UpdateCountVehiclesFixer(RuleFixer):
  def __init__(self, **args):
    RuleFixer.__init__(self, "UpdateCountVehicles", "Corregir vehiculos", True)

  def getEditableAttributes(self, issue):
    return list(AGRUPACIONES.keys()) + ["OBSERVACIONES"]

  """
  # Esto era un intento por si dejabamos que TOTAL_VEHICULOS fuera editable
  def canFix(self,modifiedIssue, originalIssue):
    totalVehiculos = 0;
    for key in AGRUPACIONES.keys():
      valueToChange = originalIssue.get(key)
      if valueToChange != None:
        totalVehiculos += valueToChange
    return  originalIssue.get('TOTAL_VEHICULOS_DESCUADRE') + totalVehiculos == modifiedIssue.getInt('TOTAL_VEHICULOS_DGT')

  def getCanFixMessage(self, modifiedIssue, originalIssue):
    if self.canFix(modifiedIssue, originalIssue):
      return None
    return u"Los valores suministrados no arreglan la incidencia. Sugerencia: TOTAL_VEHICULOS_DESCUADRE = %d"%(modifiedIssue.getInt('TOTAL_VEHICULOS_DGT')-totalVehiculos)
  """  

  def fix(self,feature, issue):
    if feature.getType().get("LID_ACCIDENTE") == None:
      # Si no es la tabla de accidentes no hacemos nada
      return

    totalVehiculos = self.copyIssueValuesToFeature(feature,issue)

    descuadre = feature.getInt('TOTAL_VEHICULOS_DGT') - totalVehiculos
    feature.set('TOTAL_VEHICULOS',totalVehiculos)
    feature.set('TOTAL_VEHICULOS_DESCUADRE',descuadre)

    feature.set('OBSERVACIONES', issue.get('OBSERVACIONES'))

  def copyIssueValuesToFeature(self, feature, issue):
    totalVehiculos = 0;
    for key in AGRUPACIONES.keys():
      valueToChange = issue.get(key)
      if valueToChange != None:
        totalVehiculos += valueToChange
      if feature.get(key)!=issue.get(key):
        feature.set(key, valueToChange)
    return totalVehiculos

class CountVehiclesRule(Rule):
  def __init__(self, factory, **args):
    Rule.__init__(self, factory)

  def execute(self, report, feature):
    if feature.getType().get("LID_ACCIDENTE") == None:
      # Si no es la tabla de accidentes no hacemos nada
      return
    titularidad_accidente = feature.get("TITULARIDAD_VIA")
    storeVehiculos= feature.getStore().getStoresRepository().getStore("ARENA2_VEHICULOS")
    #storeVehiculos= self.getSourceRepository().getStore("ARENA2_VEHICULOS")
    accidente = feature.get("ID_ACCIDENTE")

    if accidente !=None:
      ## Rellenar por campos de la feature
      # Mantiene el none
      # no es lo mismo que llegue un None 
      # a que se confirme porque no tiene valores en la tabla
      # de vehiculos con que es 0
      conteoPorFeature = { 'NUM_TURISMOS': None,
        'NUM_FURGONETAS': None,
        'NUM_CAMIONES': None,
        'NUM_AUTOBUSES': None,
        'NUM_CICLOMOTORES': None,
        'NUM_MOTOCICLETAS': None,
        'NUM_BICICLETAS': None,
        'NUM_OTROS_VEHI': None,
        'NUM_VMP' : None,
        'NUM_BICICLETASELECTRICAS' : None,
        'NUM_DESCONOCIDOS' : None
        
      }
      totalVehiculosRegistrados = 0
      hayNulos = False
      for key in conteoPorFeature.keys():
        value = feature.getOrDefault(key, None)
        conteoPorFeature[key] = value
        if value != None:
          totalVehiculosRegistrados += value
        else:
          hayNulos = True

      ## Conteo por la tabla asociada de vehiculos
      builder = ExpressionUtils.createExpressionBuilder()
      expression = builder.eq(builder.variable("ID_ACCIDENTE"), builder.constant(accidente)).toString()
      conteoPorTablas = { 'NUM_TURISMOS': 0,
        'NUM_FURGONETAS': 0,
        'NUM_CAMIONES': 0,
        'NUM_AUTOBUSES': 0,
        'NUM_CICLOMOTORES': 0,
        'NUM_MOTOCICLETAS': 0,
        'NUM_BICICLETAS': 0,
        'NUM_OTROS_VEHI': 0,
        'NUM_VMP' : 0,
        'NUM_BICICLETASELECTRICAS' : 0,
        'NUM_DESCONOCIDOS' : 0
        }
      fset = storeVehiculos.getFeatureSet(expression)
      totalFichasDeVehiculos = fset.getSize()
      fsetIterable = fset.iterable()
      for f in fset:
        tipoVehiculo = f.get("TIPO_VEHICULO")
        keyValue = getFieldNameFromTypeVehicle(tipoVehiculo)
        if keyValue!=None:
          conteoPorTablas[keyValue]+=1
        else:
          if tipoVehiculo > MAXIMUM_VALID_VEHICLE_TYPE:
            conteoPorTablas['NUM_OTROS_VEHI']+=1
          else:
            conteoPorTablas["NUM_DESCONOCIDOS"]+=1
          
      DisposeUtils.dispose(fsetIterable)
      DisposeUtils.dispose(fset)
      DisposeUtils.dispose(storeVehiculos)


      if self.getMode() == RULE_MODE_IMPORTER:
      
        totalVehiculosDGT = feature.getInt("TOTAL_VEHICULOS") # Estamos importando y los campos DGT todavia no existen
        toReport = False
        builder = StringBuilder()
        for key in conteoPorTablas.keys():
          n = conteoPorFeature[key]
          if n == None:
            n = 0
          if conteoPorTablas[key] != n:
            if toReport:
              builder.append(", ")
            toReport = True
            builder.append(key+" valor:"+str(conteoPorFeature[key])+u" corrección:"+str(conteoPorTablas[key]))

        if totalFichasDeVehiculos != totalVehiculosDGT:
            if toReport:
              builder.append(", ")
            toReport = True
            builder.append("TOTAL_VEHICULOS"+" valor:"+str(totalVehiculosDGT)+u" corrección:"+str(totalFichasDeVehiculos))
        
        descuadre = totalVehiculosDGT - totalFichasDeVehiculos
        if toReport:
          report.add( feature.get("ID_ACCIDENTE"),
                    CODERR_NUM_XXX_NO_COINCIDEN,
                    u"Vehículos no coinciden: %s." % (
                      builder.toString(),
                    ),
                    fixerId = "UpdateCountVehicles", 
                    selected=True,
                    NUM_TURISMOS=conteoPorTablas['NUM_TURISMOS'],
                    NUM_FURGONETAS=conteoPorTablas['NUM_FURGONETAS'],
                    NUM_CAMIONES=conteoPorTablas['NUM_CAMIONES'],
                    NUM_AUTOBUSES=conteoPorTablas['NUM_AUTOBUSES'],
                    NUM_CICLOMOTORES=conteoPorTablas['NUM_CICLOMOTORES'],
                    NUM_MOTOCICLETAS=conteoPorTablas['NUM_MOTOCICLETAS'],
                    NUM_BICICLETAS=conteoPorTablas['NUM_BICICLETAS'],
                    NUM_OTROS_VEHI=conteoPorTablas['NUM_OTROS_VEHI'],
                    NUM_VMP=conteoPorTablas['NUM_VMP'],
                    NUM_BICICLETASELECTRICAS=conteoPorTablas['NUM_BICICLETASELECTRICAS'],
                    NUM_DESCONOCIDOS=conteoPorTablas['NUM_DESCONOCIDOS'],
                    TOTAL_VEHICULOS=totalFichasDeVehiculos,
                    TOTAL_VEHICULOS_DESCUADRE=descuadre,
                    TOTAL_VEHICULOS_DGT=totalVehiculosDGT,
                    DESCRIPCION=feature.get('DESCRIPCION'),
                    OBSERVACIONES=feature.get('OBSERVACIONES')
                  )

      else: #RULE_MODE_VALIDATOR
        totalVehiculosDGT = feature.getInt("TOTAL_VEHICULOS_DGT")
        descuadre = totalVehiculosDGT - totalVehiculosRegistrados

        if hayNulos:

          toReport = False
          builder = StringBuilder()
          for key in conteoPorFeature.keys():
            n = conteoPorFeature[key]
            if n == None:
              conteoPorFeature[key] = 0
              if toReport:
                builder.append(", ")
              toReport = True
              builder.append(key+u" valor: Null corrección: 0")

          report.add( feature.get("ID_ACCIDENTE"),
                    CODERR_NUM_XXX_NULOS,
                    "NUM_XXX con nulos: %s." % (
                      builder.toString(),
                    ),
                    fixerId = "UpdateCountVehicles", 
                    selected=True,
                    NUM_TURISMOS=conteoPorFeature['NUM_TURISMOS'],
                    NUM_FURGONETAS=conteoPorFeature['NUM_FURGONETAS'],
                    NUM_CAMIONES=conteoPorFeature['NUM_CAMIONES'],
                    NUM_AUTOBUSES=conteoPorFeature['NUM_AUTOBUSES'],
                    NUM_CICLOMOTORES=conteoPorFeature['NUM_CICLOMOTORES'],
                    NUM_MOTOCICLETAS=conteoPorFeature['NUM_MOTOCICLETAS'],
                    NUM_BICICLETAS=conteoPorFeature['NUM_BICICLETAS'],
                    NUM_OTROS_VEHI=conteoPorFeature['NUM_OTROS_VEHI'],
                    NUM_VMP=conteoPorFeature['NUM_VMP'],
                    NUM_BICICLETASELECTRICAS=conteoPorFeature['NUM_BICICLETASELECTRICAS'],
                    NUM_DESCONOCIDOS=conteoPorFeature['NUM_DESCONOCIDOS'],
                    TOTAL_VEHICULOS=totalVehiculosRegistrados,
                    TOTAL_VEHICULOS_DESCUADRE=descuadre,
                    TOTAL_VEHICULOS_DGT=feature.get('TOTAL_VEHICULOS_DGT'),
                    DESCRIPCION=feature.get('DESCRIPCION'),
                    OBSERVACIONES=feature.get('OBSERVACIONES')
                  )

        if feature.getInt("TOTAL_VEHICULOS_DGT") != totalVehiculosRegistrados: # + feature.getInt("TOTAL_VEHICULOS_DESCUADRE"):
          report.add( feature.get("ID_ACCIDENTE"),
                    CODERR_TOTAL_VEHICULOS_NO_COINCIDEN,
                    "Total vehiculos registrados no coincide, SUM(NUM_XXX): %s, DGT: %s, descuadre: %s." % (totalVehiculosRegistrados, feature.get("TOTAL_VEHICULOS_DGT"), descuadre),
                    fixerId = "UpdateCountVehicles", 
                    selected=False,
                    NUM_TURISMOS=conteoPorFeature['NUM_TURISMOS'],
                    NUM_FURGONETAS=conteoPorFeature['NUM_FURGONETAS'],
                    NUM_CAMIONES=conteoPorFeature['NUM_CAMIONES'],
                    NUM_AUTOBUSES=conteoPorFeature['NUM_AUTOBUSES'],
                    NUM_CICLOMOTORES=conteoPorFeature['NUM_CICLOMOTORES'],
                    NUM_MOTOCICLETAS=conteoPorFeature['NUM_MOTOCICLETAS'],
                    NUM_BICICLETAS=conteoPorFeature['NUM_BICICLETAS'],
                    NUM_OTROS_VEHI=conteoPorFeature['NUM_OTROS_VEHI'],
                    NUM_VMP=conteoPorFeature['NUM_VMP'],
                    NUM_BICICLETASELECTRICAS=conteoPorFeature['NUM_BICICLETASELECTRICAS'],
                    NUM_DESCONOCIDOS=conteoPorFeature['NUM_DESCONOCIDOS'],
                    TOTAL_VEHICULOS=totalVehiculosRegistrados,
                    TOTAL_VEHICULOS_DESCUADRE=descuadre,
                    TOTAL_VEHICULOS_DGT=feature.get('TOTAL_VEHICULOS_DGT'),
                    DESCRIPCION=feature.get('DESCRIPCION'),
                    OBSERVACIONES=feature.get('OBSERVACIONES')
                  )

class CountVehiclesRuleFactory(RuleFactory):
  def __init__(self):
    RuleFactory.__init__(self,"[GVA] Numero de vehiculos")

  def checkRequirements(self):
    s = checkRequirements()
    if s != None:
      return self.getName()+u".\nNo  es posible realizar las comprobaciones de número de vehículos.\n"+s
    return None

  def create(self, **args):
    return CountVehiclesRule(self, **args)


# -------------------------------------------------------------
# Se limita a sustituir nulos por ceros en los NUM_XXX
class NumVehiclesTransform(Transform):
  def __init__(self, factory, **args):
    Transform.__init__(self, factory)

  def apply(self, feature, *args):
    if feature.getType().get("LID_ACCIDENTE") == None:
      # Si no es la tabla de accidentes no hacemos nada
      return
    for key in AGRUPACIONES.keys():
      if feature.getOrDefault(key, None) == None:
        feature.set(key, 0)

class NumVehiclesTransformFactory(TransformFactory):
  def __init__(self):
    TransformFactory.__init__(self,"[GVA] Sustituir nulos por ceros en NUM_XXX")

  def checkRequirements(self):
    s = checkRequirements()
    if s != None:
      return self.getName()+".\nNo  es posible realizar las transformaciones en el numero de vehiculos\n"+s
    return None
    
  def create(self,  **args):
    return NumVehiclesTransform(self, **args)


# -------------------------------------------------------------
# 
class CountVehiclesTransform(Transform):
  def __init__(self, factory, **args):
    Transform.__init__(self, factory)
    self.agrupaciones = {
    'NUM_VMP' : [28],
     'NUM_BICICLETASELECTRICAS' : [31],
     'NUM_DESCONOCIDOS' : [29],
     'NUM_OTROS_VEHI' : [8,9,10,11,12,13,14,18,22,23,24,25,26,27]
     }

  def apply(self, feature, *args):
    if feature.getType().get("LID_ACCIDENTE") == None:
      # Si no es la tabla de accidentes no hacemos nada
      return
    storeVehiculos= self.getSourceRepository().getStore("ARENA2_VEHICULOS")
    
    accidente = feature.get("ID_ACCIDENTE")

    if accidente !=None:
      ## Rellenar por campos de la feature
      # Mantiene el none
      # no es lo mismo que llegue un None 
      # a que se confirme porque no tiene valores en la tabla
      # de vehiculos con que es 0
      conteo = { 'NUM_TURISMOS': 0,
        'NUM_FURGONETAS': 0,
        'NUM_CAMIONES': 0,
        'NUM_AUTOBUSES': 0,
        'NUM_CICLOMOTORES': 0,
        'NUM_MOTOCICLETAS': 0,
        'NUM_BICICLETAS': 0,
        'NUM_OTROS_VEHI': 0,
        'NUM_VMP': 0,
        'NUM_BICICLETASELECTRICAS': 0,
        'NUM_DESCONOCIDOS': 0
      }

      ## Conteo por la tabla asociada de vehiculos
      builder = ExpressionUtils.createExpressionBuilder()
      expression = builder.eq(builder.variable("ID_ACCIDENTE"), builder.constant(accidente)).toString()
      fset = storeVehiculos.getFeatureSet(expression).iterable()
      for f in fset:
        tipoVehiculo = f.get("TIPO_VEHICULO")
        keyValue = self.getFieldNameFromTypeVehicle(tipoVehiculo) # propio
        if keyValue!=None:
          conteo[keyValue]+=1
        elif getFieldNameFromTypeVehicle(tipoVehiculo)==None: # global
          conteo["NUM_DESCONOCIDOS"]+=1
          
      DisposeUtils.dispose(fset)
      DisposeUtils.dispose(storeVehiculos)

      for key in conteo.keys():
        if key in self.agrupaciones.keys():
          feature.set(key, conteo[key])

      totalVehiculos = (feature.getInt('NUM_TURISMOS') + 
        feature.getInt('NUM_FURGONETAS') + 
        feature.getInt('NUM_CAMIONES') + 
        feature.getInt('NUM_AUTOBUSES') + 
        feature.getInt('NUM_CICLOMOTORES') + 
        feature.getInt('NUM_MOTOCICLETAS') + 
        feature.getInt('NUM_BICICLETAS') + 
        feature.getInt('NUM_OTROS_VEHI') + 
        feature.getInt('NUM_VMP') + 
        feature.getInt('NUM_BICICLETASELECTRICAS') + 
        feature.getInt('NUM_DESCONOCIDOS')
        )

      descuadre = feature.getIntOrDefault('TOTAL_VEHICULOS_DGT',0) - totalVehiculos
      feature.set('TOTAL_VEHICULOS',totalVehiculos)
      feature.set('TOTAL_VEHICULOS_DESCUADRE',descuadre)
  
  def getFieldNameFromTypeVehicle(self, value):
    if value==None:
      return None
    fieldName = getFieldNameFromTypeVehicle(value)
    if fieldName != None:
      return fieldName

    for fieldName, grupo in self.agrupaciones.items():
      toAssign = value in grupo
      if toAssign:
        return fieldName
    return None

class CountVehiclesTransformFactory(TransformFactory):
  def __init__(self):
    TransformFactory.__init__(self,u"[GVA] Conteo de bicicletas eléctricas, VMP, otros vehículos y cálculo del descuadre")

  def checkRequirements(self):
    s = checkRequirements()
    if s != None:
      return self.getName()+u".\nNo  es posible realizar las transformaciones en el conteo de bicicletas eléctricas, VMP, otros vehículos y cálculo del descuadre\n"+s
    return None
    
  def create(self,  **args):
    return CountVehiclesTransform(self, **args)

    
def selfRegister():
  manager = getArena2ImportManager()
  manager.addRuleFactory(CountVehiclesRuleFactory())
  manager.addRuleFixer(UpdateCountVehiclesFixer())

  manager.addRuleErrorCode(
    CODERR_NUM_XXX_NO_COINCIDEN,
    u"%s - Numero vehículos no coinciden" % CODERR_NUM_XXX_NO_COINCIDEN
  )
  manager.addRuleErrorCode(
    CODERR_NUM_XXX_NULOS,
    u"%s - NUM_XXX con nulos" % CODERR_NUM_XXX_NULOS
  )
  manager.addRuleErrorCode(
    CODERR_TOTAL_VEHICULOS_NO_COINCIDEN,
    u"%s - Total vehiculos / DGT no coinciden" % CODERR_TOTAL_VEHICULOS_NO_COINCIDEN
  )

  manager.addTransformFactory(NumVehiclesTransformFactory())
  manager.addTransformFactory(CountVehiclesTransformFactory())

  manager.addReportAttribute("NUM_TURISMOS",Integer, size=10, label="Turismos", isEditable=True, group=u"Conteo vehículos")
  manager.addReportAttribute("NUM_FURGONETAS",Integer, size=10, label="Furgonetas", isEditable=True, group=u"Conteo vehículos")
  manager.addReportAttribute("NUM_CAMIONES",Integer, size=10, label="Camiones", isEditable=True, group=u"Conteo vehículos")
  manager.addReportAttribute("NUM_AUTOBUSES",Integer, size=10, label=u"Autobuses", isEditable=True, group=u"Conteo vehículos")
  manager.addReportAttribute("NUM_CICLOMOTORES",Integer, size=10, label="Ciclomotores", isEditable=True, group=u"Conteo vehículos")
  manager.addReportAttribute("NUM_MOTOCICLETAS",Integer, size=10, label="Motocicletas", isEditable=True, group=u"Conteo vehículos")
  manager.addReportAttribute("NUM_BICICLETAS",Integer, size=10, label="Bicicletas", isEditable=True, group=u"Conteo vehículos")

  manager.addReportAttribute("NUM_BICICLETASELECTRICAS",Integer, size=10, label=u"Bicicletas eléctricas", isEditable=True, group=u"Conteo vehículos")
  manager.addReportAttribute("NUM_VMP",Integer, size=10, label=u"Veh. movilidad personal", isEditable=True, group=u"Conteo vehículos")
  manager.addReportAttribute("NUM_DESCONOCIDOS",Integer, size=10, label=u"Veh. desconocidos", isEditable=True, group=u"Conteo vehículos")
  
  manager.addReportAttribute("NUM_OTROS_VEHI",Integer, size=10, label=u"Otros Vehículos", isEditable=True, group=u"Conteo vehículos")
  
  manager.addReportAttribute("TOTAL_VEHICULOS",Integer, size=10, label=u"Total Vehículos", isEditable=False, group=u"Conteo vehículos")
  manager.addReportAttribute("TOTAL_VEHICULOS_DGT",Integer, size=10, label=u"Total Vehículos DGT", isEditable=False, group=u"Conteo vehículos")
  manager.addReportAttribute("TOTAL_VEHICULOS_DESCUADRE",Integer, size=10, label=u"Descuadre de vehículos", isEditable=False, group=u"Conteo vehículos")

  #manager.addReportAttribute("DESCRIPCION",String, dataProfile="Text", size=4096, label=u"Descripción", isEditable=False, cellEditor=ToolsSwingLocator.getTextEditorManager().createTextEditor(), group=u"Descripción y observaciones")
  #manager.addReportAttribute("OBSERVACIONES",String, dataProfile="Text", size=4096, label=u"Observaciones", isEditable=True, cellEditor=ToolsSwingLocator.getTextEditorManager().createTextEditor(), group=u"Descripción y observaciones")

  


    
def main(*args):
  #test()
  selfRegister()
  pass
