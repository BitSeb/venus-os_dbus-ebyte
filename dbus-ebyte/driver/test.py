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
import dbusmon
from gi.repository import GLib
#from dbusmon import DbusMon
from threading import Thread
from enum import Enum,auto

#print (dir(module.ebyteio))

# our own packages
sys.path.insert(1, os.path.join(os.path.dirname(__file__), '../ext/velib_python'))
sys.path.append("/opt/victronenergy/dbus-systemcalc-py/ext/velib_python")
from vedbus import VeDbusService

import ext.pyModbusTCP.utils


VERSION =   "0.1"


pvPower = 0
SOC = 0
dbusWatch = None

class GridFeedbackMode(Enum):
        PERCENT_100 =   0
        PERCENT_60  =   1
        PERCENT_30  =   2
        PERCENT_0   =   3

class GridFeedbackPercent(Enum):
        PERCENT_100 =   100
        PERCENT_60  =   60
        PERCENT_30  =   30
        PERCENT_0   =   0

class Heating_Viessmann_SmartGrid(Enum):
        NORMAL      =   0
        BLOCKING    =   1
        HEATING     =   2
        HEATING_MAX =   3


def get_ModeByBitValues(bitValues) -> int:
    retval=0
    retval+=bitValues[1]*1
    retval+=bitValues[0]*2
    return retval

def get_GridFeedbackPercentByMode(mode=0) -> int:
    Percent=100
    ModeVal=GridFeedbackMode(mode)
   # print ("ModeVal")
   # print (ModeVal.name)
    PercentVal=GridFeedbackPercent[ModeVal.name]
   # print ("PercentVal")
   # print (PercentVal)
    Percent=PercentVal.value
    return Percent


def getDevice() -> str:
# Get the port we need to use from the argument
    if len(sys.argv) > 1:
        port = sys.argv[1]
        if port == "TTY":
                logging.debug("Stopping ebyte: " + str(port) + " is excluded")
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
        sys.exit(1)
        #return "/dev/ttyUSB9"

class SystemBus(dbus.bus.BusConnection):
    def __new__(cls):
        return dbus.bus.BusConnection.__new__(cls, dbus.bus.BusConnection.TYPE_SYSTEM)
 
class SessionBus(dbus.bus.BusConnection):
    def __new__(cls):
        return dbus.bus.BusConnection.__new__(cls, dbus.bus.BusConnection.TYPE_SESSION)
 
def dbusconnection():
    return SessionBus() if 'DBUS_SESSION_BUS_ADDRESS' in os.environ else SystemBus()


class DbusEbyteService(object):
    def __init__(self, connection, ebyteConn, address, paths={}, servicename="com.victronenergy.switch.",deviceinstance=0,productid=0, productname="Ebyte I/O"):
        #, deviceinstance, paths, productname='Grid control', connection='grid control service', productid=0):
        self._dbusConn = (
            dbus.SessionBus()
            if "DBUS_SESSION_BUS_ADDRESS" in os.environ
            else dbus.SystemBus()
        )
        self._dbusname = (servicename
                          +connection[connection.rfind("/")+1 :]
                          +("__"+str(address) if address is not None and address != 0 else "")
                        )
        try:
            self._dbusservice = VeDbusService(self._dbusname,dbusconnection(),register=False)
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


        #self._dbusservice = VeDbusService(servicename,register=False)
        self._paths = paths
        self._ebyteConn = ebyteConn

        logging.debug("%s /DeviceInstance = %d" % (servicename, deviceinstance))


        self._dbusservice.add_mandatory_paths(
            processname=__file__,
            processversion="0.0",
            connection="RS485 "+connection+"__"+str(address),
            deviceinstance=deviceinstance,
            productid=productid,
            productname=productname,
            firmwareversion=VERSION,
            hardwareversion="0.0",
            connected=1,
        )

        for path, settings in self._paths.items():
            self._dbusservice.add_path(
                path, settings['initial'], writeable=True, onchangecallback=self._handlechangedvalue)

        self._dbusservice.add_path('/State', 0x100,writeable=True,description="Switch State")
        i=deviceinstance
        switchStatus=0x0 #off
#        switchStatus=0x9 #on
        self._dbusservice.add_path('/SwitchableOutput/'+str(i)+'/Status', switchStatus, writeable=True,description="Switch Status")
        self._dbusservice.add_path('/SwitchableOutput/'+str(i)+'/Serial', switchStatus, writeable=True,description="Switch Serial")
        self._dbusservice.add_path('/SwitchableOutput/'+str(i)+'/Settings/Type', 0x0,writeable=True,description="Switch Type")
        self._dbusservice.add_path('/SwitchableOutput/'+str(i)+'/Settings/CustomName', self._ebyteConn.name,writeable=True,description="Switch Function")
        self._dbusservice.add_path('/SwitchableOutput/'+str(i)+'/Settings/ShowUIControl', True,writeable=True,description="Switch Function")
        self._dbusservice.add_path('/SwitchableOutput/'+str(i)+'/Settings/Function', 2,writeable=True,description="Switch Function")
        self._dbusservice.add_path('/SwitchableOutput/'+str(i)+'/Settings/ValidFunctions', 2,writeable=True,description="Switch Function")

        self._dbusservice.add_path('/Devices/'+str(i)+'/Serial', switchStatus, writeable=True,description="Switch Status")


#        x = Thread(target=self._startMonitor)
#        x.start()

        self._dbusservice.register()
        GLib.timeout_add(500, self._update)

    def get_text_grid_control_mode(path,value):
        return (Grid_Mode(value).name)

    def get_text_grid_feedback_mode(path,value):
        return (Feedback_Mode(value).name)

    def _update(self):
#        gridPowerZ1=self._dbusMon.dbusmon.get_value(
#            ,"/Grid/"
#            )
        StateRelais=self._ebyteConn.readDO()

        with self._dbusservice as s:
            for path, settings in self._paths.items():
                if 'update' in settings:
                    update = settings['update']
                    if callable(update):
                        s[path] = update(path, s[path])
                    else:
                        s[path] += update
                    logging.debug("%s: %s" % (path, s[path]))
#            s["/Info/LoadMode"] = NewLoadMode
        return True

    def _handlechangedvalue(self, path, value):
        logging.debug("someone else updated %s to %s" % (path, value))
        return True # accept the change

#    def _startMonitor(self):
#        logging.info("%s: Starting gridControl monitor." % (dt.now()).strftime("%c"))
#        self._dbusMon = DbusMon()


def mainEbyte():

    logging.basicConfig(level=logging.INFO)
    logging.info("%s: Starting EByte I/O Module" % (dt.now()).strftime("%c"))

    # Have a mainloop, so we can send/receive asynchronous calls to and from dbus
    DBusGMainLoop(set_as_default=True)
    dbusmon = DbusMon()

    ioBoards={}
    device = getDevice()

    #ebyteScan=module.ebyteio.ebyteio(device,1,115200)
    #modules=ebyteScan.scan(30,33)

    #print (modules)

    for address in 30,31:
        checkBoard = module.ebyteio.ebyteio(device,address,115200)
        if checkBoard is not None:
            checkBoard._init()
            ioBoards[address]=checkBoard
            #print (checkBoard)
            logging.info("Successful Ebyte connection at "+device+" and Modbus address " + str(address)
                         + " name: "+str(checkBoard.getModuleName())
                         +" modell: "+str(checkBoard.getModulModel())
                         )
        else:
            logging.warning("No Ebyte connection at "+device+" and Modbus address " + str(address))

#    ioUVZ=module.ebyteio.ebyteio(device,31,115200)
#    ioUVG=module.ebyteio.ebyteio(device,30,115200)


    helper = {}
    Instance=0
    for key_address in ioBoards:
        helper[key_address] = DbusEbyteService(
                connection=device,
                ebyteConn=ioBoards[key_address],
                address=key_address,
                deviceinstance=0,
                productname=ioBoards[key_address].modell
                #Instance
            )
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



#def SmartGirdToBitArray (Heating_Viessmann_SmartGrid mode):
#    print mode

def intTo2Cmp():
    bin(2**n+x)[-n:]


def twos_comp_np(vals, bits):
    """compute the 2's compliment of array of int values vals"""
    vals[vals & (1<<(bits-1)) != 0] -= (1<<bits)
    return vals

def twos_comp(val, bits):
    """compute the 2's complement of int value val"""
    if (val & (1 << (bits - 1))) != 0: # if sign bit is set e.g., 8bit: 128-255
        val = val - (1 << bits)        # compute negative value
    return val  


def ebyteMain():
#    main()
    SteuVESperre=False
    Heating=False
    HeatingLastState=False
    FeedInLastState=None

    data={}
    warpData={}
    cerboData={}

    cerboData["SOC"]=0
    cerboData["PVPower"]=0
    cerboData["feedOutGridPower"]=0
    cerboData["feedInGridPower"]=0
    cerboData["feedInMaxPower"]=0
    cerboData["feedInDCAllow"]=0
    cerboData["feedInACAllowNot"]=0
    cerboData["feedInLimitingActive"]=0

    global pvPower
    global SOC

    cerbo = module.extendedModbus.extendedModbusClient(host='127.0.0.1', port=502, auto_open=True, unit_id=100)
    cerboGrid = module.extendedModbus.extendedModbusClient(host='127.0.0.1', port=502, auto_open=True, unit_id=31)
    #warp3 = module.extendedModbus.extendedModbusClient(host='192.168.2.39', port=502, auto_open=True)
    gridFeedBackMaxPowerDefault=240
    gridFeedBackMaxPower=int(gridFeedBackMaxPowerDefault)
    value = cerbo.read_holding_registers(2706, 4)
    cerboMaxPowerOutGrid=int(value[0])

    print ("max Power to Grid %i00 Watt (actual set)" % cerboMaxPowerOutGrid)
    try:
        #value = cerboGrid.write_single_register(2706, gridFeedBackMaxPower)
        value = cerbo.write_single_register(2706, gridFeedBackMaxPower)
        print ("new max FeedIn Power successfull set to %i00" % gridFeedBackMaxPower)
    except:
        print ("New max FeedIn Power couldn't be set: %i00" % gridFeedBackMaxPower)

    sys.exit()
    device=getDevice()

    ioUVZ=module.ebyteio.ebyteio(device,31,115200)
    ioUVG=module.ebyteio.ebyteio(device,30,115200)

    devices=ioUVG.scan(30,32)

   # ioUVZ.showConnection()


#    SmartGirdToBitArray(Heating_Viessmann_SmartGrid.NORMAL)
#    Sys.exit(1)

#        "ladeStatus"=0,
#        "ladeDauer"=0,
#        "ladeLeistung"=0,
#        "geladeneEnergie"=0,
#    }


    print ("Ebyte start loop")
    HeatingCheckMax=20     #after x main loop we will check out heating status
    HeatingNextCheckCounter=HeatingCheckMax   # counter is the loop counter
    CerboCheckMax=2        # after x main loop cycles we get new cerbo data
    CerboNextCheckCounter=CerboCheckMax   # counter is the loop counter for the next data get cycle
    FeedInCheckMax=2        # after x main loop cycles we get new cerbo data
    FeedInNextCheckCounter=FeedInCheckMax   # counter is the loop counter for the next data get cycle
    FirstRound=1
    gridFeedBackMaxPowerDefault=24000
    gridFeedBackMaxPower=gridFeedBackMaxPowerDefault
    gridFeedbackMaxPercent=100
    steuerung=ioUVZ.readDI()
    steuveRelais=ioUVZ.readDO()
    steuveRelais=ioUVZ.readDO()

    try:
        if (steuveRelais[0] == 1):
            SteuVESperre=True
        if (steuveRelais[1] == 1):
            HeatingLastState=True
    except:
        print ("Error: Init read Relai State SteuVe Control")
        print (steuveRelais)


    while 1==1:
        nothingToDo=True
        if FirstRound==1:
            print ("Read Initial Input and Relai states ...")
        steuerung=ioUVZ.readDI()
        steuveRelais=ioUVZ.readDO()
        uvG=ioUVG.readDI()
        uvGOut=ioUVG.readDO()
        
        if (CerboNextCheckCounter >= CerboCheckMax):
            value = cerbo.read_holding_registers(843, 1)
            cerboData["SOC"] = int(value[0])
            value = cerbo.read_holding_registers(850, 1)
            cerboData["PVPower"] = int(value[0])
            value = cerbo.read_holding_registers(2706, 4)
            cerboData["feedInMaxPower"]=int(value[0]*100)
            cerboData["feedInDCAllow"]=int(value[1])
            cerboData["feedInACAllowNot"]=int(value[2])
            cerboData["feedInLimitingActive"]=int(value[3])
            try:
                value = cerboGrid.read_holding_registers(2638, 3*2)
                pList=  ext.pyModbusTCP.utils.word_list_to_long(value, big_endian=True, long_long=False)
                powerL1=twos_comp(pList[0],32)
                powerL2=twos_comp(pList[1],32)
                powerL3=twos_comp(pList[2],32)
                power=powerL1+powerL2+powerL3
            except:
                a=2

            cerboData["feedOutGridPower"] = 0
            cerboData["feedInGridPower"] = 0
            if (power < 0):
                cerboData["feedInGridPower"] = power *-1
            else:
                cerboData["feedOutGridPower"] = power


            CerboNextCheckCounter   =   -1

        CerboNextCheckCounter+=1



        if FirstRound==1:
            print ("Read Initial Input and Relai states finished ...")
            FirstRound=0




        if (HeatingNextCheckCounter >= HeatingCheckMax):
    #        value = cerbo.read_holding_registers(843, 1)
    #        cerboData["SOC"] = int(value[0])
    #        value = cerbo.read_holding_registers(850, 1)
    #        cerboData["PVPower"] = int(value[0]*10)
            SOC=cerboData["SOC"]
            pvPower=cerboData["PVPower"]

            # Relai D2 wird geschaltet (Anforderung wird durch oeffnen aktiviert)
            print ("Heating check ...")
            if pvPower >= 2500 and SOC > 90:
                Heating=True
                print ("gebe PV-Ueberschuss Heizung frei")
            else:
                print ("PV-Uberschuss Heizung keine freigabe")
                print ("SOC: %i" % SOC)
                print ("PV-Power: %i" % pvPower)

            # wir heizen , wenn wir den definierten SOC haben oder ueberschreiten
            # und entweder die Heizung heizen soll oder bereits am heizen ist
            # bleiben wir im heizen Modus
            if (SOC >= 85 and (Heating == True or HeatingLastState == True)):
                Heating=True
                print ("Bedingung fuer PV-Ueberschuss Heizung weiterhin erfuellt")
            else:
                Heating=False

            if (Heating == True and HeatingLastState == False):
                retval=ioUVZ.writeDOBit(1,True)  #Anforderung WP
                print ("aktiviere Heizungsspeicher Beladung mit Ueberschussenergie")
            elif (Heating == False and HeatingLastState == True):
                retval=ioUVZ.writeDOBit(1,False)  #Anforderung WP
                print ("deaktiviere Heizungsspeicher Beladung mit Uueberschussenergie")

            HeatingLastState=Heating
            HeatingNextCheckCounter=-1
            
        HeatingNextCheckCounter=HeatingNextCheckCounter+1
       

        # check SteuVe actions
        try:
            if steuerung and (steuerung[1] == 1) and (SteuVESperre == False):
                SteuVESperre=True
                print ("SteuVE: EVU Sperre")
                nothingToDo=False
    
            elif steuerung and (steuerung[1] == 0) and (SteuVESperre == True):
                SteuVESperre=False
                print ("SteuVE: EVU Freigabe")
                nothingToDo=False
        except:
            a = 1

 #       tempFeedback=[0, 0]
        if (FeedInNextCheckCounter >= FeedInCheckMax):
            #print (steuerung)
            tempFeedback=[0,0]
            tempFeedback[0]=int(steuerung[3])
            tempFeedback[1]=int(steuerung[2])

            #print ("Feedback Mode")
            #print (tempFeedback)
            gridMode=get_ModeByBitValues(tempFeedback)
          #  print (gridMode)
            percentFeedback=get_GridFeedbackPercentByMode(gridMode)
            print ("Percent Feedback allowed: %i" % percentFeedback)
            print (cerboData)

            #if (percentFeedback != gridFeedbackMaxPercent):
            gridFeedBackMaxPower=int(gridFeedBackMaxPowerDefault / 100 * percentFeedback)
            cerboFeedInPowerMax=cerboData["feedInMaxPower"]     

            if (gridFeedBackMaxPower != cerboFeedInPowerMax):
                #set Cerbo Max FeedIn Power
                print ("Set Feedback Max Power to %i Prozent (%i Watt) " % percentFeedback, int(gridFeedBackMaxPower*100) )
                print ("Set Feedback Max Power to %i Prozent " % percentFeedback )
                try:
                    #value = cerboGrid.write_single_register(2706, gridFeedBackMaxPower)
                    value = cerbo.write_single_register(2706, gridFeedBackMaxPower)
                    print ("new max FeedIn Power successfull set to %i" % gridFeedBackMaxPower)
                except:
                    print ("New max FeedIn Power couldn't be set: %i" % gridFeedBackMaxPower)


            FeedInNextCheckCounter=-1
            
        FeedInNextCheckCounter=FeedInNextCheckCounter+1


        if nothingToDo:
                time.sleep(.5)
                continue
   

        print ("vor Steuerung SteuVe")
        print (steuerung)
        print ("vor steuerung relais")
        print (steuveRelais)
        print ("vor uvG")
        print (uvG)
        print ("vor steuerung uVG relais")
        print (uvGOut)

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

        if (SteuVESperre):
            # deaktiviert die Ladefreigabe
            logging.info('SteuVE: Sperre Wallbox')
            warp3.write_single_coil(1000,False)
        else:
            # erlaubt die Ladefreigabe
            logging.info('SteuVE: Freigabe Wallbox')
            warp3.write_single_coil(1000,True)

        try:

#            retval=ioUVZ.writeDO(0,SteuVE)
            
            if (SteuVESperre):
                print('SteuVE: Sperre Heizung')
                logging.info('SteuVE: Sperre Heizung')
                # Relai D1 wird geschaltet (1) Heizung extern Sperren wird durch schliessen der Verbdingung aktiviert
                retval=ioUVZ.writeDOBit(0,True)  #Sperre WP
            else:
                print('SteuVE: Freigabe Heizung')
                logging.info('SteuVE: Freigabe Heizung')
                # Relai D1 wird geschaltet (0)
                retval=ioUVZ.writeDOBit(0,False)  #Freigabe WP
#            retval=ioUVZ.writeDOBit(1,SteuVE) #Anforderung Festwert
#            print ("Heizung Relais set")
#            print (retval)
        except:
            print ("Fehler beim schalten des Relais fuer die Heizung")

        try:
            steuerung=ioUVZ.readDI()
        except:
            print ("Except UVZ Digital Inputs")

        try:
            steuveRelais=ioUVZ.readDO()
        except:
            print ("Except UVZ Relais")

        try:
            uvG=ioUVG.readDI()
        except:
            print ("Except UVG Digital Inputs")

        try:
            uvGOut=ioUVG.readDO()
        except:
            print ("Except Read UVG Relais")

        warpData["ladeFreigabe"] = warp3.read_coils(1000)
        warpData["ladeFreigabeManuell"]    = warp3.read_coils(1001)

        print ("nach Steuerung SteuVe (UVZ DI)")
        print (steuerung)
        print ("nach steuerung SteuVe relais (UVZ DO)")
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



#def updateData():


def DbusParamsWatch():
#    DBusGMainLoop(set_as_default=True)
    global dbusWatch
    #dbusWatch = dbusmon.DbusMon(valueChangedCallback=updateData)
    dbusWatch = dbusmon.DbusMon()
#    mainloop = GLib.MainLoop()
#    mainloop.run()








if __name__ == '__main__':
    #ebyteMain()
#    x = Thread(target=self.ebyteMain)
#    x.start()
#    from dbus.mainloop.glib import DBusGMainLoop
    # Have a mainloop, so we can send/receive asynchronous calls to and from dbus
#    DBusGMainLoop(set_as_default=True)

 #   x = Thread(target=DbusParamsWatch)
#    x.start()

#    y = Thread(target=ebyteMain)
#    y.start()

#    self.DbusParamsWatch()

#    sys.exit()

    print ("start Ebyte loop")
    ebyteMain()
 #   mainloop = GLib.MainLoop()
#    try:
#        mainloop.run()
#    except:
    sys.exit()


