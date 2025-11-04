#!/usr/bin/env python3
import socket, json, time, logging
import numpy as np
import trossen_arm
from config import Config

# Configure logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format=Config.LOG_FORMAT,
    datefmt=Config.LOG_DATE_FORMAT
)
logger = logging.getLogger(__name__)

# ---------- Helpers ----------
def _json_default(o):
    # NumPy array -> list
    if isinstance(o, np.ndarray):
        return o.tolist()
    # Any NumPy scalar -> native Python (float/int/bool)
    if isinstance(o, np.generic):
        return o.item()
    # Fallback
    return str(o)

def json_send(sock, obj):
    data = (json.dumps(obj, default=_json_default) + "\n").encode("utf-8")
    sock.sendall(data)

def json_recv(sock, timeout=None):
    if timeout is not None:
        sock.settimeout(timeout)
    buf = bytearray()
    while True:
        ch = sock.recv(1)
        if not ch:
            return None
        if ch == b"\n":
            break
        buf.extend(ch)
    return json.loads(buf.decode("utf-8"))

def safe_to_array(data, length=None):
    """
    Convert incoming JSON field to np.ndarray(dtype=float).
    If data is None or invalid, return zeros of requested length (or empty).
    """
    if data is None:
        return np.zeros(length or 0, dtype=float)
    try:
        # If length specified and mismatch, pad/trim
        s = data

        # Extract the content inside the brackets
        numbers_str = s[s.find('[')+1:s.find(']')]

        # Split the string into a list of numbers and convert to float
        numbers = [float(x) for x in numbers_str.split(',')]

        # Convert to NumPy array
        array = np.array(numbers)

        logger.debug(f"Parsed array: {array}")
        return array

    except Exception:
        return np.zeros(length or 0, dtype=float)

# ---------- Main ----------
def main():
    logger.info("Initializing driver...")
    drv = trossen_arm.TrossenArmDriver()
    drv.configure(
        trossen_arm.Model.wxai_v0,
        trossen_arm.StandardEndEffector.wxai_v0_follower,
        Config.ARM_IP,
        False
    )

    logger.info("Moving to home...")
    drv.set_all_modes(trossen_arm.Mode.position)
    drv.set_all_positions(Config.HOME_POSITION, 3.0, True)

    logger.info(f"Starting TCP server on {Config.HOST}:{Config.PORT}...")
    with socket.create_server((Config.HOST, Config.PORT), reuse_port=True) as srv:
        conn, addr = srv.accept()
        with conn:
            logger.info(f"Client connected from {addr}")
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

            try:
                drv.set_all_modes(trossen_arm.Mode.position)
                while True:
                    msg = json_recv(conn, timeout=Config.CLIENT_TIMEOUT)
                    if msg is None:
                        logger.info("Client disconnected")
                        break

                    mtype = msg.get("type")
                    if mtype == "leader_state":
                        q = safe_to_array(msg.get("q", []))
                        dq = safe_to_array(msg.get("dq", []), length=len(q))

                        # Apply leader pos/vel to follower
                        drv.set_all_positions(q, Config.POSITION_UPDATE_DURATION, False, dq)

                        # Send back external efforts
                        efforts = drv.get_all_external_efforts()
                        logger.debug(f"External efforts: {efforts}")
                        json_send(conn, {"type": "follower_efforts", "tau_ext": efforts})

                    elif mtype == "stop":
                        logger.info("Received stop command")
                        break

                    else:
                        # Ignore unknown types
                        pass

            except (socket.timeout, socket.error) as e:
                logger.error(f"Socket error: {e}")
            except KeyboardInterrupt:
                logger.info("KeyboardInterrupt - stopping follower")
            finally:
                logger.info("Returning to home then sleep...")
                try:
                    drv.set_all_modes(trossen_arm.Mode.position)
                    drv.set_all_positions(Config.HOME_POSITION, 3.0, True)
                except Exception as e:
                    logger.error(f"[Follower] Cleanup error: {e}")

if __name__ == "__main__":
    main()
