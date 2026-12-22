#!/bin/bash

# remove comment for easier troubleshooting
#set -x

# disable driver
bash /data/apps/dbus-ebyte/disable.sh



read -r -p "Do you want to delete the install and configuration files in \"/data/apps/dbus-ebyte\" and also the logs? If unsure, just press enter. [y/N] " response
echo
response=${response,,} # tolower
if [[ $response =~ ^([yY][eE][sS]|[yY])$ ]]; then
    # remove dbus-ebyte folder
    rm -rf /data/apps/dbus-ebyte

    # remove logs
    rm -rf /var/log/dbus-ebyte

    echo "The folder \"/data/apps/dbus-ebyte\" and the logs were removed."
    echo
fi



echo "The dbus-ebyte driver was uninstalled. Please reboot."
echo
