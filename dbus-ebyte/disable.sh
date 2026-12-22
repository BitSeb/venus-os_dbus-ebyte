#!/bin/bash

# remove comment for easier troubleshooting
#set -x


echo
echo "Disabling dbus-ebyte driver..."


# remove services
rm -rf /service/dbus-ebyte


# kill driver, if still running
pkill -f "supervise dbus-ebyte"
pkill -f "multilog .* /var/log/dbus-ebyte"
pkill -f "python3 .*/dbus-ebyte/driver/dbus-ebyte.py"

# remove enable script from rc.local
sed -i "\;bash /data/apps/dbus-ebyte/enable.sh > /data/apps/dbus-ebyte/startup.log 2>&1 &;d" /data/rc.local


### needed for upgrading from older versions | start ###
# remove old install script from rc.local
sed -i "/.*dbus-ebyte.*/d" /data/rc.local
### needed for upgrading from older versions | end ###

echo "The dbus-ebyte driver was disabled".
echo
