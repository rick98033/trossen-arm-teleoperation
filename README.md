# Trossen Arm Bilateral Teleoperation

> **⚠️ EXPERIMENTAL CODE - NOT PRODUCTION READY**
>
> This code is a research prototype for bilateral teleoperation experiments. It is **NOT robust** and should be used with extreme caution. See [Limitations and Warnings](#limitations-and-warnings) below.

A minimal Python implementation for bilateral teleoperation between two Trossen robotic arms over TCP/IP.

## Overview

This system enables real-time bilateral teleoperation with force feedback between two Trossen robotic arms:

- **Leader Arm**: Human operator manipulates this arm, which sends position/velocity commands to the follower
- **Follower Arm**: Mirrors the leader's movements and sends force feedback back to the leader

## System Architecture

```
┌─────────────┐                     ┌─────────────┐
│   Leader    │  Position/Velocity  │  Follower   │
│     Arm     │ ───────────────────>│     Arm     │
│             │                     │             │
│ (External   │   Force Feedback    │ (Position   │
│  Effort     │ <───────────────────│  Control)   │
│  Control)   │                     │             │
└─────────────┘      TCP/IP         └─────────────┘
```

### Data Flow

1. **Leader → Follower**: Joint positions (`q`) and velocities (`dq`)
2. **Follower → Leader**: External efforts/torques (`tau_ext`) for force feedback
3. **Protocol**: JSON messages over TCP with newline delimiters

## Hardware Requirements

- 2x Trossen robotic arms (tested with WidowX 200 AI)
- Network connection between leader and follower computers
- Each arm must be accessible via the `trossen_arm` Python library

## Software Requirements

```
numpy>=2.2.0
trossen_arm>=1.8.0
```

## Installation

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd trossen-arm-teleoperation
   ```

2. **Install dependencies on both computers**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure network settings**

   **On leader computer**, edit `leader/config.py`:
   ```python
   FOLLOWER_HOST = "192.168.1.100"  # IP of follower computer
   LEADER_ARM_IP = "192.168.2.2"    # IP of leader arm
   ```

   **On follower computer**, edit `follower/config.py`:
   ```python
   HOST = "0.0.0.0"       # Listen on all interfaces
   PORT = 50071           # Must match leader's FOLLOWER_PORT
   ARM_IP = "192.168.2.3" # IP of follower arm
   ```

## Usage

### Starting the System

**Important**: Always start the follower before the leader!

1. **On the follower computer**:
   ```bash
   cd follower
   python main.py
   ```

   You should see:
   ```
   Initializing driver...
   Moving to home...
   Starting TCP server on 0.0.0.0:50071...
   ```

2. **On the leader computer**:
   ```bash
   cd leader
   python main.py
   ```

   You should see:
   ```
   Initializing driver...
   Moving to home position...
   Connecting to follower at 192.168.1.100:50071...
   Connected. Starting teleoperation...
   ```

3. **Operate**: Gently move the leader arm. The follower should mirror your movements, and you should feel resistance on the leader based on forces at the follower.

4. **Stop**: Press `Ctrl+C` on either computer. Both arms will return to home and sleep.

### Configuration Options

#### Leader (`leader/config.py`)

| Parameter | Default | Description |
|-----------|---------|-------------|
| `FOLLOWER_HOST` | `"192.168.1.100"` | IP address of follower computer |
| `FOLLOWER_PORT` | `50071` | TCP port to connect to |
| `LEADER_ARM_IP` | `"192.168.2.2"` | IP of leader Trossen arm |
| `TELEOP_SECONDS` | `1000` | Max duration of teleoperation session |
| `FORCE_FEEDBACK_GAIN` | `0.1` | Gain for force feedback (lower = softer) |
| `HOME_POSITION` | `[0, 0, 0, 0, 0, 0, 0]` | Joint positions for home configuration |

#### Follower (`follower/config.py`)

| Parameter | Default | Description |
|-----------|---------|-------------|
| `HOST` | `"0.0.0.0"` | Interface to listen on |
| `PORT` | `50071` | TCP port for incoming connections |
| `ARM_IP` | `"192.168.2.3"` | IP of follower Trossen arm |
| `HOME_POSITION` | `[0, 0, 0, 0, 0, 0, 0]` | Joint positions for home configuration |
| `CLIENT_TIMEOUT` | `5000.0` | Timeout for receiving leader messages (ms) |

## Message Protocol

### Leader → Follower

```json
{
  "type": "leader_state",
  "q": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7],
  "dq": [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07]
}
```

### Follower → Leader

```json
{
  "type": "follower_efforts",
  "tau_ext": "[0.5, -0.3, 0.1, 0.0, -0.2, 0.4, 0.1]"
}
```

Note: The `tau_ext` field is currently sent as a string representation due to serialization quirks. Both leader and follower parse it correctly.

### Stop Command

```json
{
  "type": "stop"
}
```

## Code Structure

```
trossen-arm-teleoperation/
├── leader/
│   ├── main.py       # Leader arm control logic
│   └── config.py     # Leader configuration
├── follower/
│   ├── main.py       # Follower arm control logic
│   └── config.py     # Follower configuration
├── requirements.txt  # Python dependencies
└── README.md         # This file
```

## Limitations and Warnings

### ⚠️ CRITICAL SAFETY WARNINGS

1. **NO SAFETY LIMITS**: This code has minimal safety checks. Arms can move into dangerous configurations.
2. **NO COLLISION DETECTION**: Arms will not detect or avoid collisions with objects or people.
3. **NO EMERGENCY STOP**: There is no emergency stop mechanism beyond Ctrl+C.
4. **FORCE FEEDBACK RISKS**: Improper force feedback gain can cause unstable oscillations or damage.

### Known Issues

1. **Brittle String Parsing**: The `tau_ext` field is parsed with fragile string manipulation that will break on unexpected formats.
2. **No Reconnection Logic**: If connection drops, both programs must be restarted.
3. **No Message Buffering**: Messages are sent byte-by-byte, which is extremely inefficient.
4. **Fixed Timeout Values**: Timeouts are hardcoded in milliseconds/seconds inconsistently.
5. **No State Validation**: No checks for NaN, infinity, or out-of-range joint values.
6. **Poor Error Handling**: Most errors will crash the program rather than gracefully recovering.
7. **No Calibration**: Assumes both arms start at the same home position.
8. **No Latency Compensation**: Network delays can cause instability in bilateral control.

### Not Production Ready Because:

- ❌ No unit tests
- ❌ No integration tests
- ❌ No input validation
- ❌ No error recovery
- ❌ No logging to file
- ❌ No performance monitoring
- ❌ No security (plaintext TCP)
- ❌ No authentication
- ❌ Hardcoded magic numbers
- ❌ Inconsistent units (ms vs seconds)
- ❌ Global exception handlers too broad
- ❌ No graceful degradation
- ❌ Thread-unsafe (not that it uses threads, but it should)

## Troubleshooting

### Leader can't connect to follower

- Verify follower is running first
- Check `FOLLOWER_HOST` in `leader/config.py`
- Ping the follower computer: `ping 192.168.1.100`
- Check firewall settings on both computers
- Verify port 50071 is not in use: `netstat -an | grep 50071`

### Arms move jerkily or oscillate

- Reduce `FORCE_FEEDBACK_GAIN` in `leader/config.py`
- Check network latency: `ping` between computers
- Ensure arms are not experiencing mechanical resistance
- Verify both arms started from the same home position

### Connection drops during operation

- Check network stability
- Verify both computers are on same subnet
- Check for wireless interference if using WiFi
- Restart both programs (no auto-reconnect implemented)

### "Socket error" or "Connection reset"

- The connection was lost. Restart both programs.
- Check network cable/WiFi connection
- Verify no firewall is blocking the connection mid-stream

### Arms don't return to home on exit

- Check for Python exceptions in the terminal
- Manually move arms to safe position
- Restart the arm controller if needed
- Check that `HOME_POSITION` in config is correct

## Development Notes

### Improving Robustness (TODO)

- [ ] Add input validation for all joint positions/velocities
- [ ] Implement proper message framing (4-byte length prefix)
- [ ] Add automatic reconnection logic
- [ ] Implement safety limits (joint limits, velocity limits, effort limits)
- [ ] Add emergency stop mechanism
- [ ] Proper logging to file with rotation
- [ ] Add latency monitoring and compensation
- [ ] Implement graceful degradation on network issues
- [ ] Add unit tests for message parsing
- [ ] Replace string parsing with proper JSON parsing
- [ ] Add calibration routine for home position sync
- [ ] Implement watchdog timer for connection health

### For Production Use

This code should be considered a **proof-of-concept only**. For production teleoperation:

1. Use a proper robotics framework (ROS 2, OROCOS, etc.)
2. Implement proper real-time control loops
3. Add comprehensive safety systems
4. Use time-stamped messages with clock synchronization
5. Implement proper state machines
6. Add extensive testing and validation
7. Use secure communication protocols
8. Add user authentication and authorization

## Contributing

Contributions to improve safety and robustness are welcome! However, please note this is research code and not actively maintained for production use.

Before contributing:
1. Test thoroughly on actual hardware
2. Add safety checks for any new features
3. Document limitations clearly
4. Do not remove existing warnings

## Citation

If you use this code in research, please note it as experimental teleoperation code and cite any relevant publications from your work.

## License

This is experimental research code. Use at your own risk.

## Acknowledgments

Built for bilateral teleoperation research with Trossen WidowX robotic arms.

---

**REMEMBER**: This code is **not robust**. Always have a physical emergency stop available and never leave the system running unattended. Test incrementally and be prepared to power off the arms immediately if unexpected behavior occurs.
