#!/usr/bin/env python3

import time
#import minimalmodbus
#import read_serial_data

from ext.pyModbusTCP.client import ModbusClient
from ext.pyModbusTCP.utils import (decode_ieee, encode_ieee, long_list_to_word,
                               word_list_to_long)





class extendedModbusClient(ModbusClient):
    """A ModbusClient class with float support."""
    def read_input_registers_32(self, address, number=1):
        reg_l = self.read_input_registers(address, number * 2)
        if reg_l:
            return [word_list_to_long(reg_l)]
        else:
            return None

    def read_float(self, address, number=1):
        """Read float(s) with read holding registers."""
        reg_l = self.read_input_registers(address, number * 2)
        if reg_l:
            return [decode_ieee(f) for f in word_list_to_long(reg_l)]
        else:
            return None

    def write_float(self, address, floats_list):
        """Write float(s) with write multiple registers."""
        b32_l = [encode_ieee(f) for f in floats_list]
        b16_l = long_list_to_word(b32_l)
        return self.write_multiple_registers(address, b16_l)



