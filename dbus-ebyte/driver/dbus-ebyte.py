#!/usr/bin/env python3

import sys
import time
import logging
import os
from datetime import datetime as dt  # for UTC time stamps for logging

import module.ebyteio
import module.extendedModbus
import dbus
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
#from dbusmon import DbusMon
from threading import Thread
from enum import Enum,auto

#print (dir(module.ebyteio))

# our own packages
sys.path.insert(1, os.path.join(os.path.dirname(__file__), '../ext/velib_python'))
sys.path.append("/opt/victronenergy/dbus-systemcalc-py/ext/velib_python")
from vedbus import VeDbusService
from ve_utils import get_vrm_portal_id 
from settingsdevice import SettingsDevice

VERSION =   "0.1"


def getDevice() -> str:
# Get the port we need to use from the argument
    if len(sys.argv) > 1:
        port = sys.argv[1]
        if port == "TTY":
                logging.debug("Stopping ebyte: " + str(port) + " is excluded")
                print("Stopping ebyte: " + str(port) + " is excluded")
                sleep(60)
                sys.exit(1)

        return port
        #else:
        #    logger.debug("Stopping dbus-serialbattery: " + str(port) + " is excluded trough the config file")
        #    sleep(60)
        #    # exit with error in order that the serialstarter goes on
        #    sys.exit(1)
    else:
        # just for MNB-SPI
        logging.info("No Port specified")
        print("No Port specified")
        sys.exit(1)
        #return "/dev/ttyUSB9"

class SystemBus(dbus.bus.BusConnection):
    def __new__(cls):
        return dbus.bus.BusConnection.__new__(cls, dbus.bus.BusConnection.TYPE_SYSTEM)
 
class SessionBus(dbus.bus.BusConnection):
    def __new__(cls):
        return dbus.bus.BusConnection.__new__(cls, dbus.bus.BusConnection.TYPE_SESSION)


def get_bus() -> dbus.bus.BusConnection:
    return SessionBus() if "DBUS_SESSION_BUS_ADDRESS" in os.environ else SystemBus()

def dbusconnection():
    return dbus.SessionBus() if 'DBUS_SESSION_BUS_ADDRESS' in os.environ else dbus.SystemBus()


class DbusEbyteService(object):

    def setupDevice(self):
        self.settings = SettingsDevice(
        #bus=dbusconnection(),
        bus=self._dbusConn,
        supportedSettings={
        'DO_0_CustomName': [self._settingsPath+'/DO/0/CustomName', '', 0, 0],
        'DO_1_CustomName': [self._settingsPath+'/DO/1/CustomName', '', 0, 0],
        'DO_2_CustomName': [self._settingsPath+'/DO/2/CustomName', '', 0, 0],
        'DO_3_CustomName': [self._settingsPath+'/DO/3/CustomName', '', 0, 0],
        'DI_0_CustomName': [self._settingsPath+'/DI/0/CustomName', '', 0, 0],
        'DI_1_CustomName': [self._settingsPath+'/DI/1/CustomName', '', 0, 0],
        'DI_2_CustomName': [self._settingsPath+'/DI/2/CustomName', '', 0, 0],
        'DI_3_CustomName': [self._settingsPath+'/DI/3/CustomName', '', 0, 0]
        },
        eventCallback=self.handle_changed_setting
        )

#        self.settings_from_dbus = self.get_settings_with_values(
#            get_bus(),
#            "com.victronenergy.settings",
#            "/Settings/Devices",
#        )


    def handle_changed_setting(setting, oldvalue, newvalue):
        print ('setting changed, setting: %s, old: %s, new: %s' % (setting, oldvalue, newvalue))


    def __init__(self, connection, ebyteConn, address, paths={}, servicename="com.victronenergy.switch.",deviceinstance=0, productid=0x0, productname="Ebyte I/O"):
        self._dbusConn = (
            dbus.SessionBus()
            if "DBUS_SESSION_BUS_ADDRESS" in os.environ
            else dbus.SystemBus()
        )

        print ("1: "+servicename)
        serialPort=(connection[connection.rfind("/")+1 :])
        servicename+=serialPort
        print ("2: "+servicename)
        servicename+=("__"+str(address) if address is not None and address != 0 else "")
        print ("3: "+servicename)
        print (connection)
        print (address)

        #self._dbusname = (servicename
        #                  +connection[connection.rfind("/")+1 :]
        #                  +("__"+str(address) if address is not None and address != 0 else "")
        #)
        self._dbusname = str(servicename)
        self._dbusnameDI = "com.victronenergy.digitalinput.input0"
        self._paths = paths
        self._ebyteConn = ebyteConn
        self._dbusservice = None
        self._dbusserviceDI = None
        self._dbusserviceDO = None
        self._settingsPath = "/Settings/Devices/Ebyte_"+str(address)
        self.settings = None
        self.settings_from_dbus = None



        try:
           # self._dbusservice: VeDbusService = VeDbusService(self._dbusname, get_bus(), register=False)
           # self._dbusservice                = VeDbusService(self._dbusname, dbusconnection(), register=False)
           self._dbusservice: VeDbusService   = VeDbusService(self._dbusname, get_bus(), register=False)
        except Exception:
            (
                exception_type,
                exception_object,
                exception_traceback,
            ) = sys.exc_info()
            file = exception_traceback.tb_frame.f_code.co_filename
            line = exception_traceback.tb_lineno
            logging.error(f"Exception occurred: {repr(exception_object)} of type {exception_type} in {file} line #{line}")
            sys.exit();


        self.setupDevice()

        logging.debug("%s /DeviceInstance = %d" % (servicename, deviceinstance))


        print (self._ebyteConn)

        self._dbusservice.add_path( "/ProcessName", __file__, writeable=False )
        self._dbusservice.add_path( "/ProcessVersion", "0.0", writeable=False )
        self._dbusservice.add_path( "/Connected", 1, writeable=False )
        self._dbusservice.add_path( "/Connection", str(connection)+"__"+str(address), writeable=False )
        self._dbusservice.add_path( "/DeviceInstance", deviceinstance, writeable=False )
        self._dbusservice.add_path( "/ProductId", productid, writeable=False )
#        self._dbusservice.add_path( "/ProductName", productname, writeable=False )
        #self._dbusservice.add_path( "/ProductName", str(self._ebyteConn.getModuleName()), writeable=False )
        self._dbusservice.add_path( "/ProductName", "Ebyte "+self._ebyteConn.getModuleModel(), writeable=False )
        self._dbusservice.add_path( "/Model", self._ebyteConn.getModuleModel(), writeable=False )
        #self._dbusservice.add_path( "/FirmwareVersion", VERSION, writeable=False )
        self._dbusservice.add_path( "/FirmwareVersion", self._ebyteConn.getModuleFirmwareVersion(), writeable=False )
        self._dbusservice.add_path( "/HardwareVersion", "0.0", writeable=False )

        for path, settings in self._paths.items():
            self._dbusservice.add_path(
                path, settings['initial'], writeable=True, onchangecallback=self._handlechangedvalue)


        i=deviceinstance
        switchStatusOn=0x9 #on
        switchStatusOff=0x0 #off
        serial="0.0"
        #serial=self._ebyteConn.GetSerial()

        #self._dbusservice.add_path('/Devices/Serial', serial, writeable=True,description="Switch Status")


        maxRelais=0
        maxRelais=self._ebyteConn.getDO()

        print ("max Relais: "+str (maxRelais))

        if maxRelais > 0:
            DOStates = self._ebyteConn.readDO()
            # https://github.com/victronenergy/venus/wiki/dbus#switch
            # Generic /State 100 => Modul enabled => displayed in UI
            self._dbusservice.add_path('/State', 0x100, writeable=True, description="State Ebyte Module")
       
        print ("registering Relais")
        for i in range (0, maxRelais):

            customName='' if not (self.settings["DO_"+str(i)+"_CustomName"]) else self.settings["DO_"+str(i)+"_CustomName"]
            switchName=str(i)
            defaultName="Relais " + str(i)
            print (defaultName)

            self._dbusservice.add_path('/SwitchableOutput/'+switchName+'/Name', defaultName, writeable=False, description="Switch Name") # Name of the device
            self._dbusservice.add_path('/SwitchableOutput/'+switchName+'/Status', switchStatusOn if (DOStates[i] == 1) else switchStatusOff, writeable=False, description="Switch Status") # is the device available? On / Off

            self._dbusservice.add_path('/SwitchableOutput/'+switchName+'/State', DOStates[i] , writeable=True, onchangecallback=self._handleSwitchableState, description="Switch State requested")  # on or off request
            # auto mode 0 = Manual mode 1 = Auto mode => not controllable by UI
            self._dbusservice.add_path('/SwitchableOutput/'+switchName+'/Auto', 0, writeable=True,description="Switch Auto or Manual Mode")

#            self._dbusservice.add_path('/SwitchableOutput/'+switchName+'/Serial', serial, writeable=True, description="Switch Serial")

            self._dbusservice.add_path('/SwitchableOutput/'+switchName+'/Settings/Group', str(self._ebyteConn.name), writeable=(False if self._ebyteConn.name != "" else True), description="Switch Group")
            # self._dbusservice.add_path('/SwitchableOutput/'+switchName+'/Settings/Group', "UVZ", writeable=True,description="Switch Group")
    
            self._dbusservice.add_path('/SwitchableOutput/'+switchName+'/Settings/CustomName', customName ,writeable=True, description="Switch Custom Name", onchangecallback=self._handleCustomName)
            self._dbusservice.add_path('/SwitchableOutput/'+switchName+'/Settings/ShowUIControl', 1,writeable=True,description="Switch UI available")

            #Type of Switch 1 = toggle
            self._dbusservice.add_path('/SwitchableOutput/'+switchName+'/Settings/Type', 1,writeable=True,description="Switch Type")
            self._dbusservice.add_path('/SwitchableOutput/'+switchName+'/Settings/ValidTypes', 15,writeable=False,description="Switch valid function types")

            #function 2=manual (only available option for I/O extender
            self._dbusservice.add_path('/SwitchableOutput/'+switchName+'/Settings/Function', 2,writeable=True,description="Switch Function")
            self._dbusservice.add_path('/SwitchableOutput/'+switchName+'/Settings/ValidFunctions', 15,writeable=False,description="Switch Function")

            # 0 = active high (NO) 1 = active low (NC)
            self._dbusservice.add_path('/SwitchableOutput/'+switchName+'/Settings/Polarity', 0,writeable=True, description="Switch Function")


        print ("registering Relais finsihed")
        maxDigitalInputs=0
        maxDigitalInputs = self._ebyteConn.getDI()


        # com.victronenergy.settings /Settings/DigitalInput/[n]/
        #  1/AlarmSetting': 0,
        # '1/Count': 0,
        # '1/CustomName': '',
        # '1/InvertAlarm': 0,
        # '1/InvertTranslation': 0,
        # '1/Multiplier': 0.001,
        # '1/Type': 0,

        print ("Add DI")

        if maxDigitalInputs > 0:
            DIStates = self._ebyteConn.readDI()
            DIType=10
#            self.iDIService = VeDbusService("com.victronenergy.digitalinputs.ebyte"+str(address),dbusconnection(),register=False)
#            self.iDISettings = VeDbusService("com.victronenergy.settings.ebyte"+str(address),dbusconnection(),register=False)
            for i in range (0, maxDigitalInputs ):
                #ioName=str(address)+str(i)
                ioName=str(i)
                defaultName="Digital Input " + str(i)
                customName=''
#                self.iDISettings.add_path('/Settings/DigitalInput/'+ioName+'/Type', DIType, writeable=False,description="Input Type")
#                self.iDISettings.add_path('/Settings/DigitalInput/'+ioName+'/Multiplier', 1, writeable=False,description="Input Multiplier")
#                self.iDISettings.add_path('/Settings/DigitalInput/'+ioName+'/InvertTranslation', 0, writeable=True,description="Input inverted")
#                self.iDISettings.add_path('/Settings/DigitalInput/'+ioName+'/AlarmSetting', 0, writeable=True,description="Input Alarm On")
#                self.iDISettings.add_path('/Settings/DigitalInput/'+ioName+'/InvertAlarm', 0, writeable=True,description="Input Alarm inverted")
#                self.iDISettings.add_path('/Settings/DigitalInput/'+ioName+'/Count', 0, writeable=True,description="Input Count")
#                self.iDISettings.add_path('/Settings/DigitalInput/'+ioName+'/CustomName', "Ebyte "+str(address)+"_"+str(i), writeable=True,description="Input Custom Name")

               #com.victronenergy.digitalinputs/Devices/x/Label

#                iDIService="_dbusserviceDI"+str(i)
                #self.iDIService = VeDbusService("com.victronenergy.digitalinputs.input"+ioName,dbusconnection(),register=False)
#                self.iDIService.add_path('/Alarm', 0, writeable=True,description="Input Alarm")
#                self.iDIService.add_path('/Count', 0, writeable=True,description="Input Count")
#                self.iDIService.add_path('/State', 0, writeable=True,description="Input State")
#                self.iDIService.add_path('/Type', DIType, writeable=True,description="Input Type")
                label="Ebyte I/O: "
                if self._ebyteConn.name:
                    #label+=self._ebyteConn.name
                    label+=self._ebyteConn.getModuleName()
                else:
                    label+=str(address)
                label+=" Digital input "+str(i)
 #               self.iDIService.add_path('/Devices/'+ioName+"/Label", label, writeable=True,description="Input Label")
 #               self.iDIService.add_path('/Devices/'+ioName+"/Type", DIType, writeable=True,description="Input Type")
                # https://github.com/victronenergy/venus/wiki/dbus#generic-input-api 
                self._dbusservice.add_path('/GenericInput/'+ioName+"/Value", DIStates[i], writeable=False, description="Input Value")
                # Status 0x100 = OK
                self._dbusservice.add_path('/GenericInput/'+ioName+"/Status", 0x9, writeable=False, description="Status of Input")
                self._dbusservice.add_path('/GenericInput/'+ioName+"/Name", defaultName , writeable=False, description="Default Name of Input")
                
                self._dbusservice.add_path('/GenericInput/'+ioName+"/Settings/Group", str(self._ebyteConn.name) , writeable=True, description="Default Name of Input")
                self._dbusservice.add_path('/GenericInput/'+ioName+"/Settings/CustomName", customName , writeable=True, description="Default Name of Input")
                self._dbusservice.add_path('/GenericInput/'+ioName+"/Settings/ShowUIInput", 1 , writeable=True, description="Default Name of Input")
                # 0 = Discrete Input 0/1
                self._dbusservice.add_path('/GenericInput/'+ioName+"/Settings/Type", 1 , writeable=True, description="Default Name of Input")
                self._dbusservice.add_path('/GenericInput/'+ioName+"/Settings/ValidTypes", 7 , writeable=False, description="Default Name of Input")
                self._dbusservice.add_path('/GenericInput/'+ioName+"/Settings/Unit", "/open-closed" , writeable=True, description="Default Name of Input")
                # DigitalInputMode 1 = DigitalInput 2 = Toggle Switch
                self._dbusservice.add_path('/GenericInput/'+ioName+"/Settings/DigitalInputMode", 1 , writeable=True, description="Default Name of Input")


#        x = Thread(target=self._startMonitor)
#        x.start()

#        self.iDISettings.register()
#        self.iDIService.register()
        print ("before register")
        print (self._dbusservice)
        self._dbusservice.register()
        print ("after register")
        GLib.timeout_add(500, self._update)
        print ("after register self._update")

    def get_text_grid_control_mode(path,value):
        return (Grid_Mode(value).name)

    def get_text_grid_feedback_mode(path,value):
        return (Feedback_Mode(value).name)

    def _update(self):

        switchStatusOn=0x9 #on
        switchStatusOff=0x0 #off
        with self._dbusservice as s:
            if self._ebyteConn.getDI() > 0:
                StateDI=self._ebyteConn.readDI()
                for i in range (0, self._ebyteConn.getDI() ):
                #    print ("Updateing DI "+str(i))
                    try:
                        s['/GenericInput/'+str(i)+"/Value"] = StateDI[i]
                    except:
                        return False

            if self._ebyteConn.getDO() > 0:
                StateDO=self._ebyteConn.readDO()
                for i in range (0, self._ebyteConn.getDO() ):
                    try:
#                        s['/SwitchableOutput/'+str(i)+"/State"] = bool(True if (StateDO[i] == 1) else False)
                        s['/SwitchableOutput/'+str(i)+"/Status"] = switchStatusOn  if (StateDO[i] == 1) else switchStatusOff

                    except Exception as e:
                        print (e)
                        return False

#            for path, settings in self._paths.items():
#                if 'update' in settings:
#                    update = settings['update']
#                    if callable(update):
#                        s[path] = update(path, s[path])
#                    else:
#                        s[path] += update
#                    logging.debug("%s: %s" % (path, s[path]))
#            s["/Info/LoadMode"] = NewLoadMode
        return True

    def _handlechangedvalue(self, path, value):
        logging.debug("someone else updated %s to %s" % (path, value))
        print("someone else updated %s to %s" % (path, value))
        return True # accept the change

    def _handleSwitchableState(self, path, value):
        # /SwitchableOutput/1/State
        switchStatusOn=0x9 #on
        switchStatusOff=0x0 #off
        print("Switch Relais: %s to %s" % (path, value))
        parts=path.split('/')
        relais=int(parts[2])
        print ("Switch Relais: "+str(relais))
        try:
            with self._dbusservice as s:
                try:
                    if relais == 3:
                        self._ebyteConn.restartDevice()
                    print ("Relais: "+str(relais)+" "+str (value))
                    back=self._ebyteConn.writeDOBit(relais, bool(value))
                    StateDO=self._ebyteConn.readDO()
                    print ("StateDO: " + str(StateDO))
                    #s['/SwitchableOutput/'+str(relais)+"/State"] = bool(True if (StateDO[i] == 1) else False)
                    #s['/SwitchableOutput/'+str(relais)+"/State"] = StateDO[i]
                    s['/SwitchableOutput/'+str(relais)+"/Status"] = switchStatusOn if (StateDO[relais] == 1) else switchStatusOff
                except Exception as e:
                    print ("Error: DOBit "+ str(relais))
                    print (e)

                logging.debug("switch %s to %s" % (path, value))
                print("switch %s to %s" % (path, value))
        except:
            return False
        return True # accept the change

#    def _startMonitor(self):
#        logging.info("%s: Starting gridControl monitor." % (dt.now()).strftime("%c"))
#        self._dbusMon = DbusMon()

    def _handleCustomName(self, path, value) -> str:
        """
        Callback function to set a custom name for the battery.

        This function sets a custom name for the battery by updating the settings on the D-Bus.
        It logs the result of the operation and returns the new value if the operation was successful,
        otherwise it returns None.

        :param path: The D-Bus path where the custom name should be set.
        :param value: The custom name to set.
        :return: The custom name if the operation was successful, otherwise None.
        """
        print (f'CustomName changed to "{value}" "{path}"')
#        result = self.settings[path]=value
#        result = self.set_settings(
#            get_bus(),
#            "com.victronenergy.settings",
#            self.path_module,
#            "CustomName",
#            value,
#        )
#        logger.debug(f'CustomName changed to "{value}" for {self.path_battery}: {result}')
        return value if result else None

def main():

    logging.basicConfig(level=logging.INFO)
    logging.info("%s: Starting EByte I/O Module" % (dt.now()).strftime("%c"))

    from dbus.mainloop.glib import DBusGMainLoop
    # Have a mainloop, so we can send/receive asynchronous calls to and from dbus
    DBusGMainLoop(set_as_default=True)

    ioBoards={}
    device = getDevice()

    #ebyteScan=module.ebyteio.ebyteio(device,1,115200)
    #modules=ebyteScan.scan(30,33)

    #print (modules)

    for address in 30,31:
        checkBoard = module.ebyteio.ebyteio(device,address,115200)
        if checkBoard is not None:
            checkBoard._initModel()
            ioBoards[address]=checkBoard
            #print (checkBoard)
            logging.info("Successful Ebyte connection at "+device+" and Modbus address " + str(address)
                         + " name: "+str(checkBoard.getModuleName())
                         +" modell: "+str(checkBoard.getModuleModel())
                         )
        else:
            logging.warning("No Ebyte connection at "+device+" and Modbus address " + str(address))

#    ioUVZ=module.ebyteio.ebyteio(device,31,115200)
#    ioUVG=module.ebyteio.ebyteio(device,30,115200)



    print (ioBoards)

    helper = {}
    Instance=0
    for key_address in ioBoards:
        try:
            helper[key_address] = DbusEbyteService(
                    connection=device,
                    ebyteConn=ioBoards[key_address],
                    address=key_address,
                    deviceinstance=key_address,
                    productname=ioBoards[key_address].modell
                    #Instance
                )
        except Exception as X:
            print ("Exception registering helper for I/O Board")
            print (X)

        if not helper[key_address]:
            logging.error(
                "ERROR >>> Problem with ebyte set up at "
                + device
                + (" and this Modbus address: " + str(key_address) )
            )
            sys.exit(1)
#        else:
#            GLib.timeout_add(
#            500,
#            lambda: poll_battery(mainloop),
#            )

        Instance+=1



#    print (pvac_output)

    logging.info('Connected to dbus, and switching over to GLib.MainLoop() (= event based)')
    mainloop = GLib.MainLoop()
    try:
        mainloop.run()
    except KeyboardInterrupt:
        pass
    #finally:

    sys.exit()


def _handlechangedvalue(self, path, value):
        logging.info("D-BUS update for %s to %s" % (path, value))
        # call Set Modus Function for Path
        if path in self._paths:
            settings = self._paths[path]
            if 'set' in settings:
                setFunc = settings['set']
                if callable(setFunc):
                    try:
                        retval=setFunc(value=value)
                        print ("Retval Update: %s value set %s" %(retval,value))
                        #return retval # accept the change
                        return True # accept the change
                    except:
                        logging.info ("set %s for path %s failed to update value %s" % (setFunc,path,value))
                        return False # accept the change
                elif setFunc == None:
                    logging.info ("set for path %s is None " % (path))
                    return True
                else:
                    logging.info ("set for path %s is not a callable function" % (path))
            else:
                logging.info ("set for path %s not found" % (path))
                return True

        else:
            logging.info ("Path %s not found" % (path))
        return False # accept the change



if __name__ == '__main__':


    print ("starte ebyte.io")
    main()
    sys.exit(0)
    
    print ("legacy mode ebyte.io")

    SteuVE=False
    try:
        warp3 = module.extendedModbus.extendedModbusClient(host='192.168.2.39', port=502, auto_open=True)
        device=getDevice()

        ioUVZ=module.ebyteio.ebyteio(device,31,115200)
        ioUVG=module.ebyteio.ebyteio(device,30,115200)

        devices=ioUVZ.scan(30,32)
    except Exception as X:
        print ("Exception at init")
        print (X)

   # ioUVZ.showConnection()

    data={}
    warpData={}

#        "ladeStatus"=0,
#        "ladeDauer"=0,
#        "ladeLeistung"=0,
#        "geladeneEnergie"=0,
#    }


    while 1==1:
        steuerung=ioUVZ.readDI()
        steuveRelais=ioUVZ.readDO()
        uvG=ioUVG.readDI()
        uvGOut=ioUVG.readDO()
#        print ("steuerung[0]")
#        print (steuerung)
#        print (steuerung[0])
#        print ("steuerung relais")
#        print (steuveRelais)
#        print ("uvG")
#        print (uvG)

        if steuerung and steuerung[0] is False: # if steuerung is not None else True:
            time.sleep(.5)
            continue

        elif steuerung and (steuerung[0] == 0) and (SteuVE == True):
            SteuVE=False
            print ("SteuVE: EVU Sperre")
    
        elif steuerung and (steuerung[0] == 1) and (SteuVE == False):
            SteuVE=True
            print ("SteuVE: EVU Freigabe")

        else:
            time.sleep(.5)
            continue
   

        print ("vor Steuerung SteuVe UVZ DI:")
        print (steuerung)
        print ("vor steuerung relais UVZ DO: 1 = Heizung Sperre 2 = Heizung Anforderung")
        print (steuveRelais)
        print ("vor UVG: Licht")
        print (uvG)

        warpData["ladeStatus"]         = warp3.read_input_registers_32(1002, 1)
        warpData["ladeDauer"]         = warp3.read_input_registers_32(1008, 1)
        warpData["ladeLeistung"]     = warp3.read_input_registers_32(2002, 1)
        warpData["ladeFreigabe"]        = warp3.read_coils(1000)
        warpData["ladeFreigabeManuell"] = warp3.read_coils(1001)

#digital Out muesste gelesen und ausgegeben werden
# die Multis mussen beim charging ebenfalls deaktiviert bzw. auf 0 Watt geregelt werden.
# zukuenftig kann die Grid Consum Wattleistung gesetzt werden...

        print ("vor steuerung warp3")
        print (warpData)

        warp3.write_single_coil(1000,SteuVE)

        try:
            print ("Heizung Relais EVU-Sperre Freigabe ")
            if SteuVE:
                retval=ioUVZ.writeDOBit(0,0)
            else:
                retval=ioUVZ.writeDOBit(0,1)
            print (retval)
        except:
            print ("Fehler beim schalten des Relais fuer die Heizung EVU Sperre / externe Sperre")

        try:
            steuerung=ioUVZ.readDI()
        except:
            print ("Except DI UVZ")

        try:
            steuveRelais=ioUVZ.readDO()
        except:
            print ("Except DO UVZ")

        try:
            uvG=ioUVG.readDI()
        except:
            print ("Except DI UVG")

        try:
            uvGOut=ioUVG.readDO()
        except:
            print ("Except DO UVG")

        warpData["ladeFreigabe"] = warp3.read_coils(1000)
        warpData["ladeFreigabeManuell"]    = warp3.read_coils(1001)

        print ("nach Steuerung SteuVe UVZ DI:")
        print (steuerung)
        print ("nach steuerung relais UVZ: 1 = Heizung Sperre 2 = Heizung Anforderung")
        print (steuveRelais)
        print ("nach steuerung uVG In")
        print (uvG)
        print ("nach steuerung uVG relais")
        print (uvGOut)
        print ("nach steuerung warp3")
        print (warpData)
        
    #    ioUVZ.writeDO(steuerung)

    #    print (data)
        time.sleep(.5)
