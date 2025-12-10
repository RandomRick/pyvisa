#Dependencies:
#Python 3.7 32 bit
#PyVisa 1.7

import pyvisa
import time # for sleep
import binascii

def main():

    rm = pyvisa.ResourceManager()
    instadd = 'USB0::1155::30016::SPD3XIDC5R0737::0::INSTR'
    inst = rm.open_resource(instadd)
    inst.write_termination='\n'
    inst.read_termination='\n'
    
    time.sleep(0.1) #Wait
    inst.write('OUTP CH1,ON')
    time.sleep(2) #Wait

    inst.write('OUTP CH1,OFF') #Turn off output
    time.sleep(0.1) #Wait

    inst.write('*IDN?') #Write instrument and ask for identification string
    time.sleep(0.1) #Wait

    qStr = inst.read() #Read instrument response
    print (str(qStr)) #Print returned string
    inst.close() #Close instrument VISA session

if __name__ == '__main__':
    main()