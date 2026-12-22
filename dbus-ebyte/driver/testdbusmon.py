import dbusmon
import logging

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


if __name__ == '__main__':
    startMonitoring()
