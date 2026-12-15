# encoding: utf-8

import gvsig

#from addons.AccidentRate.importrules import geocode
from addons.AccidentRate.importrules import titularidad
from addons.AccidentRate.importrules import conflicto
from addons.AccidentRate.importrules import peatones
from addons.AccidentRate.importrules import conteoVehiculos
from addons.AccidentRate.importrules import valoresDisponibles
from addons.AccidentRate.importrules import fechaCierre
from addons.AccidentRate.importrules import geocode
from addons.AccidentRate.importrules.codigoINE import codigoINE
from addons.AccidentRate.importrules import asignarMedidasAforos
from addons.AccidentRate.importrules import asignarTipoDiaCit
from addons.AccidentRate.importrules import asignarEdad
from addons.AccidentRate.importrules import victimas
from addons.AccidentRate.importrules import tipoAnimal

from java.lang import String
from org.gvsig.tools.swing.api import ToolsSwingLocator
from addons.Arena2Importer.Arena2ImportLocator import getArena2ImportManager

def selfRegister():
  geocode.selfRegister()
  titularidad.selfRegister()
  conflicto.selfRegister()
  peatones.selfRegister()
  conteoVehiculos.selfRegister()
  valoresDisponibles.selfRegister()
  fechaCierre.selfRegister()
  codigoINE.selfRegister()
  asignarMedidasAforos.selfRegister()
  asignarTipoDiaCit.selfRegister()
  asignarEdad.selfRegister()
  victimas.selfRegister()
  tipoAnimal.selfRegister()

  manager = getArena2ImportManager()
  manager.addReportAttribute("DESCRIPCION",String, dataProfile="Text", size=4096, label=u"Descripción", isEditable=False, cellEditor=ToolsSwingLocator.getTextEditorManager().createTextEditor(), group=u"Descripción y observaciones")
  manager.addReportAttribute("OBSERVACIONES",String, dataProfile="Text", size=4096, label=u"Observaciones", isEditable=True, cellEditor=ToolsSwingLocator.getTextEditorManager().createTextEditor(), group=u"Descripción y observaciones")
  

def main(*args):
  selfRegister()