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
    logger.debug(f"Sending: {data}")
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
        arr = np.asarray(data, dtype=float)
        if length is not None and arr.size != length:
            out = np.zeros(length, dtype=float)
            n = min(length, arr.size)
            if n > 0:
                out[:n] = arr[:n]
            return out
        return arr
    except Exception:
        return np.zeros(length or 0, dtype=float)

# ---------- Main ----------
def main():
    logger.info("Initializing driver...")
    drv = trossen_arm.TrossenArmDriver()
    drv.configure(
        trossen_arm.Model.wxai_v0,
        trossen_arm.StandardEndEffector.wxai_v0_leader,
        Config.LEADER_ARM_IP,
        False
    )

    logger.info("Moving to home position...")
    drv.set_all_modes(trossen_arm.Mode.position)
    drv.set_all_positions(Config.HOME_POSITION, 3.0, True)

    logger.info(f"Connecting to follower at {Config.FOLLOWER_HOST}:{Config.FOLLOWER_PORT}...")
    with socket.create_connection((Config.FOLLOWER_HOST, Config.FOLLOWER_PORT), timeout=Config.CONNECTION_TIMEOUT) as sock:
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        logger.info("Connected. Starting teleoperation...")
        time.sleep(Config.STARTUP_DELAY)

        drv.set_all_modes(trossen_arm.Mode.external_effort)

        t_end = time.time() + Config.TELEOP_SECONDS
        try:
            while time.time() < t_end:
                # Leader state
                q = drv.get_all_positions()
                dq = drv.get_all_velocities()
                logger.debug(f"Position: {q}")
                logger.debug(f"Velocity: {dq}")
                # Send state (NumPy handled by _json_default)
                json_send(sock, {"type": "leader_state", "q": q, "dq": dq})

                # Receive follower efforts
                msg = json_recv(sock, timeout=Config.RECEIVE_TIMEOUT)
                if msg is None:
                    logger.warning("Connection closed by follower")
                    break

                if msg.get("type") == "follower_efforts":

                    s = msg.get("tau_ext", [])

                    # Extract the content inside the brackets
                    numbers_str = s[s.find('[')+1:s.find(']')]

                    # Split the string into a list of numbers and convert to float
                    numbers = [float(x) for x in numbers_str.split(',')]

                    # Convert to NumPy array
                    tau_ext = np.array(numbers)

                
                    drv.set_all_external_efforts(
                        -Config.FORCE_FEEDBACK_GAIN * tau_ext,
                        1.0,
                        False
                    )
                # Optional: add a tiny sleep to avoid maxing a core
                time.sleep(0.1)

        except (socket.timeout, socket.error) as e:
            logger.error(f"Socket error: {e}")
        except KeyboardInterrupt:
            logger.info("KeyboardInterrupt - stopping teleoperation")
        finally:
            logger.info("Stopping session and returning to home/sleep...")
            try:
                json_send(sock, {"type": "stop"})
            except Exception:
                pass

    #Park
    try:
        drv.set_all_modes(trossen_arm.Mode.position)
        drv.set_all_positions(Config.HOME_POSITION, 3.0, True)
        drv.set_all_positions(np.zeros(drv.get_num_joints()), 2.0, True)
    except Exception as e:
        logger.error(f"[Leader] Cleanup error: {e}")

if __name__ == "__main__":
    main()
