#!/usr/bin/env python3

import sys
import logging

sys.path.append("/opt/victronenergy/dbus-systemcalc-py/ext/velib_python")

from gi.repository import GLib
from dbusmonitor import DbusMonitor  # noqa: E402
from dbus.mainloop.glib import DBusGMainLoop  # noqa: E402

# from gi.repository import GLib  # not accessed


class DbusMon(object):
#    def __init__(self):
    def __init__(self, valueChangedCallback=None, deviceAddedCallback=None,
                    deviceRemovedCallback=None, namespace="com.victronenergy", ignoreServices=[]):
        # valueChangedCallback is the callback that we call when something has changed.
        # def value_changed_on_dbus(dbusServiceName, dbusPath, options, changes, deviceInstance):
        # in which changes is a tuple with GetText() and GetValue()
        self.valueChangedCallback = valueChangedCallback
        self.deviceAddedCallback = deviceAddedCallback
        self.deviceRemovedCallback = deviceRemovedCallback
#       self.dbusTree = dbusTree
        self.ignoreServices = ignoreServices

        dummy = {"code": None, "whenToLog": "configChange", "accessLevel": None}

        self.monitorlist = {
            "com.victronenergy.battery": {
                "/Connected": dummy,
                "/ProductName": dummy,
                "/CustomName": dummy,
                "/Mgmt/Connection": dummy,
                "/DeviceInstance": dummy,
                "/Dc/0/Voltage": dummy,
                "/Dc/0/Current": dummy,
                "/Dc/0/Power": dummy,
                "/InstalledCapacity": dummy,
                "/ConsumedAmphours": dummy,
                "/Capacity": dummy,
                "/Soc": dummy,
                "/Dc/0/Temperature": dummy,
                "/Io/AllowToCharge": dummy,
                "/Io/AllowToDischarge": dummy,
                "/Io/AllowToBalance": dummy,
                "/Info/MaxChargeCurrent": dummy,
                "/Info/MaxDischargeCurrent": dummy,
                "/Info/MaxChargeVoltage": dummy,
                "/Info/ChargeMode": dummy,
            },
            "com.victronenergy.vebus": {"/Dc/0/Current": dummy, "/ProductName": dummy},
            "com.victronenergy.solarcharger": {
                "/Dc/0/Current": dummy,
                "/ProductName": dummy,
            },
            "com.victronenergy.settings": {"/Settings/CGwacs/OvervoltageFeedIn": dummy},
            "com.victronenergy.system": {
                "/SystemState/LowSoc": dummy,
                "/SystemState/BatteryLife": dummy,
            },
            "com.victronenergy.system": {
                    "/Dc/Battery/Soc": dummy,
            },
        }

        self.dbusmon = DbusMonitor(self.monitorlist)

    def print_values(self, service, mon_list):
        for path in self.monitorlist[mon_list]:
            logging.info("%s: %s" % (path, self.dbusmon.get_value(service, path)))
        logging.info("\n")
        return True


################
# test program #
################


    def startMonitoring():
        logging.basicConfig(level=logging.INFO)
        DBusGMainLoop(set_as_default=True)
        dbusmon = DbusMon()

#   # dbusmon.print_values('com.victronenergy.battery.ttyUSB2', 'com.victronenergy.battery')
    # dbusmon.print_values('com.victronenergy.vebus.ttyUSB0', 'com.victronenergy.vebus')
    # dbusmon.print_values('com.victronenergy.solarcharger.ttyUSB1', 'com.victronenergy.solarcharger')
#    dbusmon.print_values("com.victronenergy.settings", "com.victronenergy.settings")
#    dbusmon.dbusmon.set_value(
#        "com.victronenergy.settings", "/Settings/CGwacs/OvervoltageFeedIn", 0
#    )

    # GLib.timeout_add(1000, dbusmon.print_values, 'com.victronenergy.battery.ttyUSB2')
    # Start and run the mainloop
        logging.info("Battery monitor: Starting mainloop.\n")
        mainloop = GLib.MainLoop()
        mainloop.run()
        return dbusmon


#if __name__ == "__main__":
#    main()
