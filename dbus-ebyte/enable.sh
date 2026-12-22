#!/bin/bash

# remove comment for easier troubleshooting
#set -x

WORKDIR=$(dirname $0)
OVERLAY_TARGET="/data/apps/overlay-fs/data/service-templates/upper"
SERVICE_DIR="$WORKDIR/service"

# fix permissions
chmod +x /data/apps/dbus-ebyte/*.sh
chmod +x /data/apps/dbus-ebyte/driver/*.py
chmod +x /data/apps/dbus-ebyte/service/run
chmod +x /data/apps/dbus-ebyte/service/log/run



# add install-script to rc.local to be ready for firmware update
filename=/data/rc.local
if [ ! -f "$filename" ]; then
    echo "#!/bin/bash" > "$filename"
    chmod 755 "$filename"
fi



### needed for upgrading from older versions | start ###
# remove old install script from rc.local
sed -i "/.*dbus-ebyte.*/d" /data/rc.local
### needed for upgrading from older versions | end ###



# add enable script to rc.local
# log the output to a file and run it in the background to prevent blocking the boot process
grep -qxF "bash /data/apps/dbus-ebyte/enable.sh > /data/apps/dbus-ebyte/startup.log 2>&1 &" $filename || echo "bash /data/apps/dbus-ebyte/enable.sh > /data/apps/dbus-ebyte/startup.log 2>&1 &" >> $filename

cp -f $WORKDIR/ebyte.conf /data/conf/serial-starter.d/ebyte.conf


# add empty config.ini, if it does not exist to make it easier for users to add custom settings
if [ ! -d /data/etc/dbus-ebyte ]; then
	mkdir -p /data/etc/dbus-ebyte
fi

filename="/data/etc/dbus-ebyte/config.ini"
if [ ! -f "$filename" ]; then
    {
        echo "[DEFAULT]"
        echo
        echo "; If you want to add custom values/settings, then check the values/settings you want to change in \"config.default.ini\""
        echo "; and insert them below to persist future driver updates."
        echo "; NOTICE: Do not copy the whole file, but only the values/settings you want to change."
        echo
        echo "; Example (remove the semicolon \";\" to uncomment and activate the value/setting):"
        echo
	echo "; deviceinstance must be an numeric value"
	echo "; deviceinstance = 100"
    } > $filename
fi



# stop dbus-ebyte service
if [ -d "/service/dbus-ebyte" ]; then
    echo "Stop dbus-ebyte service..."
    svc -d "/service/dbus-ebyte"
fi

sleep 1

# kill driver, if still running
pkill -f "supervise dbus-ebyte"
pkill -f "multilog .* /var/log/dbus-ebyte"
pkill -f "python .*/dbus-ebyte/driver/dbus-ebyte.py"


# create symlink to service
if [ -d $OVERLAY_TARGET ]; then
	mkdir -p "$OVERLAY_TARGET/dbus-ebyte"
	echo cp -rf $SERVICE_DIR/* -t "$OVERLAY_TARGET/dbus-ebyte"
	cp -rf $SERVICE_DIR/* -t "$OVERLAY_TARGET/dbus-ebyte"
	/data/apps/overlay-fs/add-app-and-directory.sh dbus-ebyte /opt/victronenergy/service-templates
else
	echo "There is no Overlay fs available ... create symlink in service dir"
	if [ -L "/service/dbus-ebyte" ]; then
		rm /service/dbus-ebyte
	fi
	ln -s /data/apps/dbus-ebyte/service /service/dbus-ebyte
	#cp -rp "$SERVICE_DIR" -t "/opt/victronenergy/service-templates/dbus-ebyte"
fi



echo
echo "#################################"
echo "# First activation instructions #"
echo "#################################"
echo
echo "CUSTOM SETTINGS: If you want to add custom settings, then check the settings you want to change in \"/data/apps/dbus-ebyte/config.default.ini\""
echo "                 and add them to \"/data/etc/dbus-ebyte/config.ini\" to persist future driver updates."
echo
echo
line=$(cat /data/apps/dbus-ebyte/driver/dbus-ebyte.py | grep "VERSION =" | awk -F'"' '{print "v" $2}')
echo "*** dbus-ebyte $line was installed. ***"
echo
echo
