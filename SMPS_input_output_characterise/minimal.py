import pyvisa as visa
import time

SIGLENT_ADDRESS = "USB0::1155::30016::SPD3XIDC5R0737::0::INSTR"

rm = visa.ResourceManager()

psu = rm.open_resource(SIGLENT_ADDRESS)

psu.write_termination = "\n"
psu.read_termination = "\n"

answer = psu.write ("*IDN?")

#
# this delay is critical
#
time.sleep (0.1)

answer = psu.read ()

print  (f'{answer}')
