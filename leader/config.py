"""
Configuration for Leader Arm Teleoperation System
"""

import numpy as np

class Config:
    # Network settings
    FOLLOWER_HOST = "192.168.1.100"  # Change to follower computer's IP
    FOLLOWER_PORT = 50071

    # Hardware settings
    LEADER_ARM_IP = "192.168.2.2"  # Default Trossen arm IP for leader
    
    # Teleoperation settings
    TELEOP_SECONDS = 1000
    FORCE_FEEDBACK_GAIN = 0.1
    HOME_POSITION = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    
    # Communication settings
    CONNECTION_TIMEOUT = 5000.0  # milliseconds
    RECEIVE_TIMEOUT = 2000.0  # milliseconds for follower response
    STARTUP_DELAY = 1.0  # seconds before starting teleoperation ?
    
    # Logging settings
    LOG_LEVEL = "INFO"
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"