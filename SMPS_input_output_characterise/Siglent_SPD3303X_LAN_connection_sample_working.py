import pyvisa
import time

# Update with your specific IP
IP_ADDRESS = "192.168.1.122" 
RESOURCE_STR = f"TCPIP0::{IP_ADDRESS}::inst0::INSTR"

try:
    rm = pyvisa.ResourceManager('@py')
    psu = rm.open_resource(RESOURCE_STR)

    # CRITICAL SETTINGS (Based on your success)
    # VXI-11 uses the packet "End" bit, so we don't want extra newlines on write.
    psu.write_termination = "" 
    psu.read_termination = "\n" # Helps strip the newline from the response string
    psu.timeout = 2000

    # 1. Verify Identity
    print(f"Connected to: {psu.query('*IDN?')}")

    # 2. Example: Set Channel 1 to 5V, 1A
    # Note: Siglent usually uses formatting like "CH1:VOLT 5"
    print("Setting CH1 to 5V / 1A...")
    psu.write("CH1:VOLT 6.0")
    psu.write("CH1:CURR 1.0")

    # 3. Turn Output ON
    # Syntax is usually "OUTP CH1,ON" or "OUTP CH1,OFF"
    print("Turning Output CH1 ON...")
    psu.write("OUTP CH1,ON")

    # 4. Measure actual output
    # Give it a moment to settle
    time.sleep(1)
    actual_volt = psu.query("MEAS:VOLT? CH1")
    actual_curr = psu.query("MEAS:CURR? CH1")
    
    print(f"Measured Output: {actual_volt}V @ {actual_curr}A")

    # Optional: Turn off after test
    # psu.write("OUTP CH1,OFF")

except Exception as e:
    print(f"Error: {e}")

finally:
    if 'psu' in locals():
        psu.close()
    if 'rm' in locals():
        rm.close()