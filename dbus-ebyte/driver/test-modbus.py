#!/usr/bin/env python3
import minimalmodbus
import time
import os

instrument1 = minimalmodbus.Instrument('/dev/ttyACM0', 1)  # port name, slave address (in decimal)
instrument2 = minimalmodbus.Instrument('/dev/ttyACM1', 31)  # port name, slave address (in decimal)
instrument3 = minimalmodbus.Instrument('/dev/ttyACM1', 30)  # port name, slave address (in decimal)
#instrument3 = minimalmodbus.Instrument('/dev/ttyACM2', 31)  # port name, slave address (in decimal)
instrument4 = minimalmodbus.Instrument('/dev/ttyACM2', 1)  # port name, slave address (in decimal)

# print (instrument)

instrument1.serial.timeout = 0.01
instrument1.serial.baudrate = 115200
instrument2.serial.timeout = 0.04
instrument2.serial.baudrate = 115200
instrument3.serial.timeout = 0.04
instrument3.serial.baudrate = 115200
instrument4.serial.timeout = 0.01
instrument4.serial.baudrate = 115200

instrument1.close_port_after_each_call=True
instrument2.close_port_after_each_call=True
instrument3.close_port_after_each_call=True
instrument4.close_port_after_each_call=True


#print (instrument1)
#time.sleep (2)

while 1==1:

	os.system('cls' if os.name == 'nt' else 'clear')
	
	print ("Read Instrument 1 ...")
	try:
		data = instrument1.read_long(0)  # Registernumber, number of decimals
		print(data)
	except IOError:
		print ("Timeout ...")
	#	instrument1.

	print ("Read Instrument 2 ...")
	try:
#        	data = instrument2.read_register(0, 1)  # Registernumber, number of decimals
        	data1 = instrument2.read_bit(0)  # Registernumber, number of decimals
        	data2 = instrument2.read_bit(1)  # Registernumber, number of decimals
        	data3 = instrument2.read_bit(2)  # Registernumber, number of decimals
        	data4 = instrument2.read_bit(3)  # Registernumber, number of decimals
#	 EVU Sperre. Aktuell wird das Relai geschaltet, da der Rundsteuerempfaenger durchschaltet, wenn kein Signal anliegt.
#	Daher wrid das bit 2 ausgewertet (NC) um Relais 1 zu setzen. Spaeter wird dies umgestellt bzw. durch SG-Steuerung ersetzt (dann werden beide Relais binaer kodiert geschlatet

        	do0 = instrument2.read_bit(0,2)  # Registernumber, number of decimals
        	do1 = instrument2.read_bit(1,2)  # Registernumber, number of decimals
        	do2 = instrument2.read_bit(2,2)  # Registernumber, number of decimals
        	do3 = instrument2.read_bit(3,2)  # Registernumber, number of decimals
	        print (do0,do1,do2,do3)

        	instrument2.write_bit(0,data2)  # Registernumber, number of decimals
        	instrument2.write_bit(1,data1)  # Registernumber, number of decimals
        	instrument2.write_bit(2,data3)  # Registernumber, number of decimals
        	instrument2.write_bit(3,data4)  # Registernumber, number of decimals

        	do0=instrument2.read_bit(0,2)  # Registernumber, number of decimals
        	do1=instrument2.read_bit(1,2)  # Registernumber, number of decimals
        	do2=instrument2.read_bit(2,2)  # Registernumber, number of decimals
        	do3=instrument2.read_bit(3,2)  # Registernumber, number of decimals

	        print (do0,do1,do2,do3)
	        print (data1,data2,data3,data4)

	except IOError:
        	print ("Timeout ...")

	print ("Read Instrument 3 ...")
	try:
#        	data = instrument3.read_register(0, 1)  # Registernumber, number of decimals
        	data = instrument3.read_bit(0)  # Registernumber, number of decimals
	        print(data)
	except IOError:
        	print ("Timeout ...")

	print ("Read Instrument 4 ...")
	try:
        	data = instrument4.read_long(0)  # Registernumber, number of decimals
	        print(data)
	except IOError:
        	print ("Timeout ...")

	time.sleep (0.8)

