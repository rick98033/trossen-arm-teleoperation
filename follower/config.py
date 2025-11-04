"""
Configuration for Follower Arm Teleoperation System
"""

import numpy as np

class Config:
    # Network settings
    HOST = "0.0.0.0"  # listen on all interfaces
    PORT = 50071  # TCP port for the follower server
    
    # Hardware settings
    ARM_IP = "192.168.2.3"  # Default Trossen arm IP for follower
    HOME_POSITION = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])  # Joint positions for 7-DOF arm
    
    # Communication settings
    CLIENT_TIMEOUT = 5000.0  # seconds for receiving leader messages
    POSITION_UPDATE_DURATION = 1.0  # duration for position updates
    
    # Logging settings
    LOG_LEVEL = "INFO"
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"