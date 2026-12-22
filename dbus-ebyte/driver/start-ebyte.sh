#!/bin/bash

# remove comment for easier troubleshooting
#set -x

WORKDIR=$(dirname $0)
. $WORKDIR/config.sh

if [ "x$DRIVER_NAME" == "x" ] || [ "x$DRIVER_DIR" == "x" ]; then
        echo "Error: DRIVER_NAME and/or DRIVER_DIR not set!"
        exit 1
fi

. /opt/victronenergy/serial-starter/run-service.sh

#app=$(dirname $0)/$DRIVER_NAME.py

# start -x -s $tty
app="python $WORKDIR/$DRIVER_NAME.py"
args="/dev/$tty"
start $args
