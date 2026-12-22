import ext.minimalmodbus


class ebyteio:

    def __init__(self,
            device: str,
            unit: int=1,
            speed: int=115200
    ) -> None:
        self.device=device
        self.speed=speed
        self.unit=unit
        self.instrument=ext.minimalmodbus.Instrument(self.device,self.unit)
        self.instrument.serial.baudrate = self.speed
        self.instrument.close_port_after_each_call=True
        self.modell=None
        self.name=None
        self.maxDI=0
        self.maxDO=0
        self.maxAI=0
        self.serial=0
        self._initModel()


    def _initModel(self):
        try:
            self.modell=self.getModuleModel()
            self.name=self.getModuleName()
            print ("Init Module: %s" % self.modell)
            print ("Init Module: %s" % self.name)
        #    print ("Modell: \""+self.modell+"\"")
            if self.modell == "MA01-AXCX4040":
                self.maxDI=4
                self.maxDO=4
            elif self.modell == "MA01-XXCX0080":
                self.maxDO=8
            elif self.modell == "MA01-XACX0440":
                self.maxDO=4
                self.maxAI=4
            else:
                print ("modell not found: "+self.modell)
#                for x in self.modell:
#                    print (x,ord(x))
#                print ("second")
#                for x in "MA01-AXCX4040":
#                    print (x,ord(x))
#                print ("finish")
        except:
            print ("error at init")


    def showConnection(self) -> None:
        print (self.device)
        print (self.speed)
        print (self.unit)
        print (self.instrument)

    def scan(self, start: int=1, stop: int=33):
        retval={}
        for i in range (start,stop):
            inst="instrument"+str(i)
            self.inst=ext.minimalmodbus.Instrument(self.device, i)
            self.inst.serial.baudrate = self.speed
            self.inst.close_port_after_each_call=True
#           print (self.inst)
#           print (self.inst.serial)
            try:
                modulmodel=self.getModuleModel(self.inst)
                modulname=self.getModuleName(self.inst)
                retval[i]={}
                retval[i]["name"]=modulname
                retval[i]["modell"]=modulmodel
                #modulname=self.inst.read_string(0x7DE,10)
                print (str(i)+": "+modulname if modulname is not None and modulname !=0 else "")
                print (str(i)+": "+modulmodel if modulmodel is not None and modulmodel !=0 else "")
            except ext.minimalmodbus.NoResponseError:
                print ("Timeout ...: "+inst)
        return retval

    def getModuleModel(self, inst=None) -> str:
        try:
            if inst:
                modulmodel=inst.read_string(0x7D0,7)[:-1]
            else:
                modulmodel=self.instrument.read_string(0x7D0,7)[:-1]
                modulmodel=modulmodel.rstrip('\x00')
            return modulmodel
        except ext.minimalmodbus.NoResponseError:
            #print ("Timeout ...: "+self.inst.slaveaddress)
            return None

    def getModuleName(self, inst = None) -> str:
        try:
            if inst:
                modulname=inst.read_string(0x7DE,10).rstrip('\x00')
            else:
                modulname=self.instrument.read_string(0x7DE,10).rstrip('\x00')
            return modulname
        except ext.minimalmodbus.NoResponseError:
            return None

    def getModuleFirmwareVersion(self, inst = None) -> str:
        try:
            if inst:
                fwVers=inst.read_string(0x7DC,2)[:-1]
                #.rstrip('\x00')
            else:
                fwVers=self.instrument.read_string(0x7DC,2)[:-1]
                #.rstrip('\x00')
            return fwVers
        except ext.minimalmodbus.NoResponseError:
            return None

    def readDIBit(self, nr: int=0) -> int:
        try:
            #data=self.instrument.read_bit(registeraddress=0x0, number_of_bits=nr, functioncode=2)
            data=self.instrument.read_bit(nr, functioncode=2)
            return int(data)
        except IOError:
            return False

    def readDI(self):
        data={}

        if self.maxDI == 0:
            return None

        #dataDI=self.readDIBit(0)
#        dataDI=self.instrument.read_bits(0, number_of_bits=self.maxDI, functioncode=2)
        try:
            data=self.instrument.read_bits(0, number_of_bits=self.maxDI, functioncode=2)
            return data
        except:
            j=0
#        data=dataDI
#        j=1
#        print ("readDI: %i" % dataDI[1])
#        print (dataDI)
#        for i in range (0,self.maxDI):
                #data[i]=(int)self.instrument.read_bit(registeraddress=0x0,number_of_bits=8,functioncode=1)
#                data[i]=(int)(dataDI&(j))
#                j=j<<1

#        print (data)
        return data

    def readDO(self):
        data={}

        if self.maxDO == 0:
                return None

#        dataDO=self.instrument.read_bits(0,number_of_bits=self.maxDO,functioncode=1)
        try:
            data=self.instrument.read_bits(0,number_of_bits=self.maxDO,functioncode=1)
            return data
        except:
            j=0
#        j=1
#        print ("ReadDO: %i" %dataDO)
#        for i in range (0,self.maxDO):
#                #data[i]=(int)self.instrument.read_bit(registeraddress=0x0,number_of_bits=8,functioncode=1)
#                data[i]=(int)(dataDO&(j))
#                j=j<<1
#        print ("dataDO")
#        print (data)
        return data

    def writeDOBit(self, nr: int=0, value: bool=False) -> bool:
        if self.maxDO == 0:
                print ("writeDOBit: No MaxDO %s" % self.name)
                return None

        try:
            print ("NR: "+str(nr)+" Value: "+str(value))
            data=self.instrument.write_bit(nr, value)
            return True
        except IOError:
            return False

    def writeDO(self, data: int=[0,0,0,0]):
        if self.maxDO == 0:
            return None

        maxBits=0
        if len(data) <= self.maxDO:
            maxBits=len(data)
        else:
            maxBits=self.maxDO


        for i in range(0,maxBits):
            try:
                self.writeDOBit(i,data[i])
            except:
                print ("Fehler beim setzen von bit: %i" % i)

        return True

    def restartDevice(self):
            try:
                print ("Restart device")
                moduledata=self.instrument.read_register(0x834,8)
                print (str(moduledata))
#                self.writeDOBit(i,data[i])
            except Exception as e:
                print ("Error restartDevice")
                print (e)
#                print ("Fehler beim setzen von bit: %i" % i)

    def getDO(self):
        return self.maxDO

    def getDI(self):
        return self.maxDI

    def getAI(self):
        return self.maxAI
