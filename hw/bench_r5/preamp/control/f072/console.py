"""Manual USB CDC console. No automatic re-arm, reconnect or start."""
import sys
import threading
import time

ALLOWED = {"STATUS", "ARM DUMMY 500", "START", "STOP", "MEASURE", "END", "CLEAR", "TRIP"}


def session(ser):
    ser.reset_input_buffer()
    finished = threading.Event()
    writer = threading.Lock()

    def send(line):
        # Keep a heartbeat from splitting an operator command on the CDC stream.
        with writer:
            ser.write((line + "\n").encode("ascii"))


    def pump():
        due = time.monotonic()
        try:
            while not finished.is_set():
                line = ser.readline()
                if line:
                    print(line.decode("ascii", errors="replace").strip(), flush=True)
                if time.monotonic() >= due:
                    send("KEEP")
                    due = time.monotonic() + .1
        finally:
            finished.set()

    worker = threading.Thread(target=pump, daemon=True)
    worker.start()
    try:
        send("STATUS")
        while not finished.is_set():
            cmd = input().strip().upper()
            if cmd == "QUIT":
                break
            if cmd not in ALLOWED:
                print("STATUS | ARM DUMMY 500 | START | STOP | MEASURE | END | TRIP | CLEAR | QUIT")
            elif not finished.is_set():
                send(cmd)
    finally:
        finished.set()
        worker.join(1)
        # Never leave a closed operator session with a live request.
        if ser.is_open:
            send("TRIP")
            ser.flush()
            time.sleep(.05)


if __name__ == "__main__":
    import serial
    with serial.Serial(sys.argv[1], 115200, timeout=.025, write_timeout=.1) as device:
        session(device)
