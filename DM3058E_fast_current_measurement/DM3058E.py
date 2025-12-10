import pyvisa as visa
import time
import datetime
import sys

# --- Configuration ---
# NOTE: Replace this with the actual VISA resource name of your Rigol DM3058E.
# Common formats:
#   - USB: 'USB0::0x1AB1::0x096::DM3Oxxxxxxxx::INSTR'
#   - LAN: 'TCPIP0::192.168.1.100::INSTR'
# You can use `rm.list_resources()` to find the correct address.
# RIGOL_VISA_ADDRESS = 'USB0::0x1AB1::0x096::DM3OXXXXXXXXXXX::INSTR'
RIGOL_VISA_ADDRESS = 'USB0::6833::2500::DM3R191400529::0::INSTR'
MEASUREMENT_DURATION_SECONDS = 10.0
OUTPUT_FILENAME = "rigol_current_readings_AC.txt" # Updated filename to reflect AC

def read_rigol_current():
    """
    Connects to the Rigol DM3058E, reads AC current measurements for 5 seconds,
    and saves the results to a file.
    """
    rm = None
    dmm = None
    readings = []
    
    # NPLC is only used for DC measurements. For AC, the speed is determined 
    # by the internal AC filter settings. We rely on the instrument's default 
    # fast AC mode when using the MEASure command.

    try:
        print("Initializing VISA Resource Manager...")
        rm = visa.ResourceManager('@py') # Use the default backend (usually NI-VISA or PyVISA-py)

        print(f"Attempting to connect to device at: {RIGOL_VISA_ADDRESS}")
        dmm = rm.open_resource(RIGOL_VISA_ADDRESS)
        
        # Set communication parameters
        dmm.timeout = 5000  # 5 second timeout
        dmm.chunk_size = 1024 * 10  # Increase chunk size for faster reads

        # 1. Device Reset and Identification
        # inst.write('*RST')
        # print ('Got HEREREERERERERER')
        # time.sleep(2.5) # Give the device a moment to reset
        idn = dmm.query('*IDN?')
        print(f"Connected to: {idn.strip()}")

        # 2. Configure the DMM for Fast AC Current Measurement
        
        # Select AC Current Function and set to Auto-Range (default for MEASure query)
        print("Configuring DMM for AC Current measurement.")
        
        # For AC, we skip NPLC setting. The :MEASure:CURRent:AC? command sets 
        # the function and auto-ranges.
        
        # 3. Start Data Acquisition
        print("-" * 40)
        print(f"Starting rapid AC acquisition for {MEASUREMENT_DURATION_SECONDS} seconds...")
        
        start_time = time.time()
        stop_time = start_time + MEASUREMENT_DURATION_SECONDS
        
        # # Pre-query: Send the command once to ensure the device is configured for AC
        # inst.query_ascii_values(':MEASure:CURRent:AC?') 

        while time.time() < stop_time:
            # Send the measurement query and read the result
            try:
                print ("NABBING  A VAL")
                # Use query_ascii_values for faster parsing of numerical data
                reading_values = dmm.query_ascii_values(':MEASure:CURRent:AC?')
                current_time = time.time()
                
                # Check if the result is valid
                if reading_values:
                    current_reading = reading_values[0]
                    elapsed_time = current_time - start_time
                    readings.append((elapsed_time, current_reading))
                    # print(f"Time: {elapsed_time:7.3f}s | Reading: {current_reading:+.6f} A RMS")
                else:
                    print("Warning: Received no reading from device.")
                    
            except visa.errors.VisaIOError as e:
                # This often happens if the instrument is too slow to respond 
                # or if the connection is unstable.
                print(f"VISA I/O Error during read: {e}. Aborting loop.")
                break
            except Exception as e:
                print(f"An unexpected error occurred during read: {e}")
                break

        end_time = time.time()
        print("-" * 40)
        
        total_readings = len(readings)
        total_duration = end_time - start_time
        print(f"Finished acquisition.")
        print(f"Total time: {total_duration:.3f} s")
        print(f"Total readings: {total_readings}")
        if total_readings > 0:
            print(f"Readings per second: {total_readings / total_duration:.2f} Hz")
        else:
            print("No valid readings recorded.")

        # 4. Save Results to File
        with open(OUTPUT_FILENAME, 'w') as f:
            # Write header
            f.write(f"# Rigol DM3058E AC Current Data Acquisition\n")
            f.write(f"# Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"# VISA Address: {RIGOL_VISA_ADDRESS}\n")
            f.write(f"# Total Duration: {total_duration:.3f} s\n")
            f.write(f"# Total Readings: {total_readings}\n")
            f.write("# Elapsed_Time_s\tAC_Current_Reading_A_RMS\n")
            
            # Write data rows
            for elapsed_time, reading in readings:
                f.write(f"{elapsed_time:.6f}\t{reading:+.10f}\n")
                
        print(f"\nData successfully saved to {OUTPUT_FILENAME}")

    except visa.errors.VisaIOError as e:
        print(f"\n--- FATAL VISA ERROR ---")
        print(f"Could not connect or communicate with the device. Check the address and physical connection.")
        print(f"Error details: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n--- UNEXPECTED ERROR ---")
        print(f"An unexpected error occurred: {e}")
        sys.exit(1)
    finally:
        # 5. Cleanup
        if dmm:
            print("Closing instrument connection.")
            dmm.close()
        if rm:
            print("Closing resource manager.")
            rm.close()

if __name__ == '__main__':
    read_rigol_current()
