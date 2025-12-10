import pyvisa
import time
from typing import List, Tuple

SIGLENT_ADDRESS = 'USB0::1155::30016::SPD3XIDC5R0737::0::INSTR'
RIGOL_ADDRESS = 'USB0::6833::2500::DM3R191400529::0::INSTR'    # Replace with your Rigol address

# Sweep Parameters
START_VOLTAGE = 0.5  # Volts (V) - Low voltage limit
STOP_VOLTAGE = 5.0   # Volts (V) - High voltage limit
STEP_VOLTAGE = 0.1   # Volts (V) - Voltage increment/decrement size
# SETTLE_TIME = 0.5    # Seconds (s) - Time to wait for the SMPS to stabilize
DELAY_BROTHERS = 0.1 # Siglent is finnicky about needing a little delay after each write

# --- 2. CORE FUNCTIONS ---

def setup_instruments() -> Tuple[pyvisa.Resource, pyvisa.Resource]:
    """
    Returns:
        A tuple containing the Power Supply (psu) and the Rigol Multimeter (dmm) resources.
    """
    try:
        # Initialize the Resource Manager. Use '@py' to explicitly select PyVISA-Py.
        rm = pyvisa.ResourceManager('@py')

        # # List resources to confirm they are visible (optional, but good for debugging)
        # print("\nAvailable Resources:", rm.list_resources())

        # Open connections to the Power Supply (PSU) and Digital Multimeter (DMM)
        psu = rm.open_resource(SIGLENT_ADDRESS)
        psu.write_termination='\n'
        psu.read_termination='\n'
        dmm = rm.open_resource(RIGOL_ADDRESS)

        # # These two commands take their own sweet time.
        # psu.write('*RST; *CLS')
        # dmm.write('*RST; *CLS')

        # Read Identification strings for verification
        id_dmm = dmm.query('*IDN?')
        psu.write('*IDN?\n')
        time.sleep (DELAY_BROTHERS)
        id_psu = psu.read()
        print(f"\nConnected PSU: {id_psu.strip()}")
        print(f"Connected DMM: {id_dmm}")

        # Configure DMM for DC Voltage Measurement
        # CONFigure:VOLTage:DC sets the function to DCV and selects auto-range
        dmm.write ("CMDSET AGILENT")
        dmm.write('CONFigure:VOLTage:DC')
        dmm.write ("TRIG:SOURCE BUS")
        
        print("DMM configured for DC Voltage measurement.")

        # Configure PSU: Set channel 1 to output off initially
        psu.write('OUTP CH1,OFF')
        time.sleep (DELAY_BROTHERS)
        print("PSU Channel 1 set to OFF.")

        # Return the connections
        return psu, dmm

    except pyvisa.errors.VisaIOError as e:
        print(f"\n--- VISA ERROR --- \nCould not connect or communicate with instruments. Check addresses and drivers.")
        print(f"Details: {e}")
        # Return None to signal failure
        return None, None
    except Exception as e:
        print(f"\n--- GENERAL ERROR --- \nAn unexpected error occurred during setup: {e}")
        return None, None


def run_sweep(psu: pyvisa.Resource, dmm: pyvisa.Resource) -> List[Tuple[float, float, str]]:

    results = []
    sweep_start_time = time.time()
    
    # Enable PSU Output globally
    psu.write('OUTP CH1,ON')
    time.sleep (DELAY_BROTHERS)
    print("\n--- Starting Sweep ---")
    print("PSU Output ON. Sweeping...")

    def measure_point(set_v: float, direction: str):
        """Helper to set voltage, wait, read measurement, and record."""
        # 1. Set Voltage on Siglent Channel 1
        psu.write(f'CH1:VOLT {set_v:.3f}')

        # 2. Wait for system settlement
        time.sleep(DELAY_BROTHERS)
        time.sleep (1)

        # 2.5 PSU measures its own output, not mV accurate to set_v
        psu.write("MEAS:VOLT? CH1")
        time.sleep (DELAY_BROTHERS)
        psu_measure_own_vt = float(psu.read("MEAS:VOLT? CH1"))

        # 3. Read Voltage from Rigol DM3058E
        # dmm.write('MEASure:VOLTage:DC?')
        # measured_voltage_str = dmm.read()
        # measured_voltage = float(measured_voltage_str)
        # use these low-level routines to try and get cleaner measurements.
        dmm.write ("INIT")
        dmm.write ("*TRIG")
        measured_voltage_str = dmm.query ("FETCH?")
        measured_voltage = float(measured_voltage_str)

        # 4. Record result
        results.append((psu_measure_own_vt, measured_voltage, direction))
        print(f"Dir: {direction:<4} | Set: {psu_measure_own_vt:.3f} V | Measured: {measured_voltage:.6f} V")
    
    
    # --- RISING SWEEP (Turn-On Test) ---
    current_set_voltage = START_VOLTAGE
    print("\n[RISING SWEEP] Testing Turn-On Characteristics...")
    while current_set_voltage <= STOP_VOLTAGE + STEP_VOLTAGE / 2:
        try:
            measure_point(current_set_voltage, 'UP')
            current_set_voltage += STEP_VOLTAGE
        except Exception as e:
            print(f"\n[ERROR] Issue during rising sweep at set voltage {current_set_voltage:.3f} V: {e}")
            break
            
    # --- FALLING SWEEP (Hold-On/Turn-Off Test) ---
    # Start one step below the last point set in the rising sweep
    current_set_voltage = STOP_VOLTAGE - STEP_VOLTAGE
    print("\n[FALLING SWEEP] Testing Hold/Turn-Off Characteristics...")
    while current_set_voltage >= START_VOLTAGE - STEP_VOLTAGE / 2:
        try:
            measure_point(current_set_voltage, 'DOWN')
            current_set_voltage -= STEP_VOLTAGE
        except Exception as e:
            print(f"\n[ERROR] Issue during falling sweep at set voltage {current_set_voltage:.3f} V: {e}")
            break # Exit the loop on error

    # Ensure PSU returns to a safe, low state
    psu.write('VOLTage CH1,0.0')
    time.sleep (DELAY_BROTHERS)
    psu.write('OUTPut OFF')
    time.sleep (DELAY_BROTHERS)
    print("\nPSU Output OFF and voltage set to 0.0V.")

    sweep_end_time = time.time()
    print(f"--- Full Sweep Complete in {sweep_end_time - sweep_start_time:.2f} seconds ---")

    return results

# --- 3. MAIN EXECUTION ---

def display_results(results: List[Tuple[float, float, str]]):
    """
    Prints the sweep results in a formatted table.
    """
    if not results:
        print("\nNo measurement results to display.")
        return

    print("\n\n" + "="*80)
    print(f"| {'DIRECTION':<10} | {'SET VOLTAGE (V)':<20} | {'MEASURED VOLTAGE (V)':<30} |")
    print("="*80)
    for direction, set_v, measured_v in results:
        # Use reversed tuple for easier formatting from run_sweep output
        print(f"| {measured_v:<10} | {direction:<20.3f} | {set_v:<30.6f} |")
    print("="*80)
    print("\n[NOTE] The data now includes 'UP' and 'DOWN' directions, which is ideal for plotting hysteresis curves.")


if __name__ == '__main__':
    # You can change the backend here if you switch to PyVISA-Py
    # Example: psu, dmm = setup_instruments(backend='@py')
    psu, dmm = setup_instruments()

    if psu and dmm:
        try:
            sweep_data = run_sweep(psu, dmm)
            display_results(sweep_data)
        except Exception as e:
            print(f"\nFATAL EXECUTION ERROR: {e}")
        finally:
            # Ensure resources are closed even if an error occurs during the sweep
            if psu:
                try: psu.close()
                except: pass
            if dmm:
                try: dmm.close()
                except: pass
            print("\nInstrument connections closed.")