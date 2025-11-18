"""
LumaSense Smart Lighting Controller
Main control logic and state machine
"""

import time
import math
from datetime import datetime
from enum import Enum
import config
from hardware_simulator import PIRSensor, mmWaveSensor, LuxSensor, LightActuator, ManualSwitch


class SystemState(Enum):
    """System states for state machine"""
    IDLE = "IDLE"
    MOTION_DETECTED = "MOTION_DETECTED"
    PRESENCE_CONFIRMED = "PRESENCE_CONFIRMED"
    LIGHT_ON = "LIGHT_ON"
    DAYLIGHT_DIMMING = "DAYLIGHT_DIMMING"
    MANUAL_OVERRIDE = "MANUAL_OVERRIDE"
    VACANCY_TIMER = "VACANCY_TIMER"
    SENSOR_FAULT = "SENSOR_FAULT"


class Scene(Enum):
    """Lighting scenes"""
    DAY = "day"
    EVENING = "evening"
    NIGHT = "night"


class LumaSenseController:
    """Main controller for LumaSense smart lighting system"""
    
    def __init__(self, room_profile='office'):
        # Hardware components
        self.pir = PIRSensor()
        self.mmwave = mmWaveSensor()
        self.lux_sensor = LuxSensor()
        self.light = LightActuator()
        self.manual_switch = ManualSwitch()
        
        # System state
        self.state = SystemState.IDLE
        self.previous_state = SystemState.IDLE
        self.scene = Scene.DAY
        
        # Room configuration
        self.room_profile = config.ROOM_PROFILES.get(room_profile, config.ROOM_PROFILES['office'])
        self.vacancy_timer = self.room_profile['vacancy_timer']
        
        # Control variables
        self.last_presence_time = 0
        self.vacancy_countdown = 0
        self.target_lux = config.TARGET_LUX_DAY
        self.min_brightness = config.MIN_BRIGHTNESS_DAY
        self.current_brightness = 0
        self.override_start_time = 0
        
        # Sensor readings
        self.pir_state = False
        self.mmwave_state = False
        self.current_lux = 0
        
        # Statistics
        self.start_time = time.time()
        self.on_time_total = 0
        self.off_time_total = 0
        self.state_changes = 0
        self.false_offs = 0
        
        # Event log
        self.event_log = []
        
        self.log_event("System initialized", f"Room profile: {room_profile}")
    
    def log_event(self, event_type, details=""):
        """Log system events"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        log_entry = f"[{timestamp}] {event_type}: {details}"
        self.event_log.append(log_entry)
        
        if config.DEBUG_MODE:
            print(log_entry)
        
        if config.LOG_EVENTS:
            with open(config.LOG_FILE, 'a') as f:
                f.write(log_entry + '\n')
    
    def update_scene(self):
        """Update scene based on time of day"""
        current_hour = datetime.now().hour
        
        # Find current scene from schedule
        active_scene = Scene.NIGHT
        for hour, scene_name in config.SCENE_SCHEDULE:
            if current_hour >= hour:
                active_scene = Scene(scene_name)
        
        if active_scene != self.scene:
            self.scene = active_scene
            self.log_event("Scene changed", str(active_scene.value))
            
            # Update parameters based on scene
            if self.scene == Scene.DAY:
                self.target_lux = config.TARGET_LUX_DAY
                self.min_brightness = config.MIN_BRIGHTNESS_DAY
            elif self.scene == Scene.EVENING:
                self.target_lux = config.TARGET_LUX_EVENING
                self.min_brightness = config.MIN_BRIGHTNESS_EVENING
            else:  # NIGHT
                self.target_lux = config.TARGET_LUX_NIGHT
                self.min_brightness = config.MIN_BRIGHTNESS_NIGHT
    
    def read_sensors(self, person_distance=None, person_moving=False):
        """Read all sensors and update internal state"""
        # Read PIR
        self.pir_state = self.pir.read(person_distance, person_moving)
        
        # Read mmWave
        self.mmwave_state = self.mmwave.read(person_distance)
        
        # Read lux sensor
        current_hour = datetime.now().hour
        self.current_lux = self.lux_sensor.read(current_hour, self.current_brightness)
        
        return self.pir_state, self.mmwave_state, self.current_lux
    
    def calculate_required_brightness(self):
        """Calculate brightness needed to achieve target lux"""
        # Error between target and actual
        error = self.target_lux - self.current_lux
        
        # Only adjust if error exceeds hysteresis band
        if abs(error) > config.HYSTERESIS:
            # Simple proportional control
            # Assume linear relationship: 100% brightness adds ~400 lux
            brightness_change = (error / 400) * 100
            
            # Apply rate limiting
            max_change = config.RATE_LIMIT * (1.0 / config.CONTROL_LOOP_RATE)
            brightness_change = max(-max_change, min(brightness_change, max_change))
            
            # Calculate new brightness
            new_brightness = self.current_brightness + brightness_change
            new_brightness = max(self.min_brightness, min(100, new_brightness))
            
            return new_brightness
        
        return self.current_brightness
    
    def presence_detected(self):
        """Check if presence is confirmed by sensor fusion"""
        # PIR OR mmWave = initial detection
        # mmWave AND recent PIR = confirmed presence
        if self.mmwave_state:
            return True
        
        # Allow grace period after PIR trigger
        time_since_last_presence = time.time() - self.last_presence_time
        if self.pir_state and time_since_last_presence < config.HOLD_TIMEOUT:
            return True
        
        return False
    
    def update_state_machine(self):
        """Main state machine logic"""
        self.previous_state = self.state
        current_time = time.time()
        
        # Check manual override first (can happen from any state)
        if self.manual_switch.is_active():
            if self.state != SystemState.MANUAL_OVERRIDE:
                self.state = SystemState.MANUAL_OVERRIDE
                self.override_start_time = current_time
                self.log_event("State transition", f"{self.previous_state.value} -> MANUAL_OVERRIDE")
                return
        else:
            # Check if we're exiting override
            if self.state == SystemState.MANUAL_OVERRIDE:
                self.state = SystemState.IDLE
                self.log_event("State transition", "MANUAL_OVERRIDE -> IDLE (override cleared)")
                return
        
        # Main state machine logic
        if self.state == SystemState.IDLE:
            if self.pir_state:
                self.state = SystemState.MOTION_DETECTED
                self.last_presence_time = current_time
                self.log_event("State transition", "IDLE -> MOTION_DETECTED")
        
        elif self.state == SystemState.MOTION_DETECTED:
            if self.mmwave_state:
                self.state = SystemState.PRESENCE_CONFIRMED
                self.log_event("State transition", "MOTION_DETECTED -> PRESENCE_CONFIRMED")
            elif current_time - self.last_presence_time > 5:  # 5 second timeout
                self.state = SystemState.IDLE
                self.log_event("State transition", "MOTION_DETECTED -> IDLE (no confirmation)")
        
        elif self.state == SystemState.PRESENCE_CONFIRMED:
            # Check if lighting is needed (not too bright already)
            if self.current_lux < self.target_lux - config.HYSTERESIS:
                self.state = SystemState.LIGHT_ON
                self.light.turn_on(self.min_brightness)
                self.current_brightness = self.light.brightness
                self.log_event("State transition", "PRESENCE_CONFIRMED -> LIGHT_ON")
            else:
                # Enough ambient light, go back to monitoring
                self.state = SystemState.IDLE
                self.log_event("State transition", "PRESENCE_CONFIRMED -> IDLE (sufficient light)")
        
        elif self.state == SystemState.LIGHT_ON:
            if not self.presence_detected():
                # No presence, start vacancy timer
                self.state = SystemState.VACANCY_TIMER
                self.vacancy_countdown = self.vacancy_timer
                self.log_event("State transition", f"LIGHT_ON -> VACANCY_TIMER ({self.vacancy_timer}s)")
            else:
                # Presence continues, check if dimming needed
                required_brightness = self.calculate_required_brightness()
                if abs(required_brightness - self.current_brightness) > 2:  # 2% threshold
                    self.state = SystemState.DAYLIGHT_DIMMING
                    self.log_event("State transition", "LIGHT_ON -> DAYLIGHT_DIMMING")
        
        elif self.state == SystemState.DAYLIGHT_DIMMING:
            required_brightness = self.calculate_required_brightness()
            self.light.set_brightness(required_brightness, fade_time=0.1)
            self.current_brightness = self.light.brightness
            
            # Check if target reached
            if abs(required_brightness - self.current_brightness) < 1:
                self.state = SystemState.LIGHT_ON
                self.log_event("State transition", "DAYLIGHT_DIMMING -> LIGHT_ON (target reached)")
            
            # Check for absence
            if not self.presence_detected():
                self.state = SystemState.VACANCY_TIMER
                self.vacancy_countdown = self.vacancy_timer
                self.log_event("State transition", "DAYLIGHT_DIMMING -> VACANCY_TIMER")
        
        elif self.state == SystemState.VACANCY_TIMER:
            # Check if presence returned
            if self.presence_detected():
                self.state = SystemState.LIGHT_ON
                self.log_event("State transition", "VACANCY_TIMER -> LIGHT_ON (presence returned)")
            else:
                # Countdown
                self.vacancy_countdown -= (1.0 / config.CONTROL_LOOP_RATE)
                if self.vacancy_countdown <= 0:
                    self.light.turn_off()
                    self.current_brightness = 0
                    self.state = SystemState.IDLE
                    self.log_event("State transition", "VACANCY_TIMER -> IDLE (light off)")
        
        elif self.state == SystemState.MANUAL_OVERRIDE:
            # In override, maintain current light state
            # Check for timeout
            if current_time - self.override_start_time > config.OVERRIDE_TIMEOUT:
                self.manual_switch.clear()
                self.log_event("Manual override", "Auto-cleared after timeout")
        
        # Track state changes
        if self.state != self.previous_state:
            self.state_changes += 1
    
    def get_system_status(self):
        """Get comprehensive system status"""
        uptime = time.time() - self.start_time
        light_status = self.light.get_status()
        
        return {
            'state': self.state.value,
            'scene': self.scene.value,
            'uptime': f"{uptime:.1f}s",
            'light_on': self.light.is_on,
            'brightness': f"{self.current_brightness:.1f}%",
            'current_lux': f"{self.current_lux:.1f}",
            'target_lux': f"{self.target_lux:.1f}",
            'pir': self.pir_state,
            'mmwave': self.mmwave_state,
            'presence': self.presence_detected(),
            'override': self.manual_switch.is_active(),
            'vacancy_countdown': f"{self.vacancy_countdown:.1f}s" if self.state == SystemState.VACANCY_TIMER else "N/A"
        }
    
    def run_simulation_step(self, person_distance=None, person_moving=False):
        """Run one iteration of the control loop"""
        # Update time-based scene
        self.update_scene()
        
        # Read sensors
        self.read_sensors(person_distance, person_moving)
        
        # Update state machine
        self.update_state_machine()
        
        # Track statistics
        if self.light.is_on:
            self.on_time_total += (1.0 / config.CONTROL_LOOP_RATE)
        else:
            self.off_time_total += (1.0 / config.CONTROL_LOOP_RATE)
        
        # Return current status
        return self.get_system_status()


# Test the controller
if __name__ == "__main__":
    print("=== LumaSense Controller Test ===\n")
    
    controller = LumaSenseController(room_profile='office')
    
    print("Simulating presence detection and lighting control...\n")
    
    # Simulate person entering room
    print("1. Person enters room (moving, 3m distance)")
    for i in range(30):  # 3 seconds at 10Hz
        status = controller.run_simulation_step(person_distance=3, person_moving=True)
        time.sleep(0.1)
        if i % 10 == 0:
            print(f"   State: {status['state']}, Light: {status['light_on']}, Brightness: {status['brightness']}")
    
    print("\n2. Person sits down (still, 3m distance)")
    for i in range(100):  # 10 seconds
        status = controller.run_simulation_step(person_distance=3, person_moving=False)
        time.sleep(0.1)
        if i % 30 == 0:
            print(f"   State: {status['state']}, Presence: {status['presence']}, Brightness: {status['brightness']}")
    
    print("\n3. Person leaves room")
    for i in range(50):  # 5 seconds
        status = controller.run_simulation_step(person_distance=None, person_moving=False)
        time.sleep(0.1)
        if i % 10 == 0:
            print(f"   State: {status['state']}, Vacancy: {status['vacancy_countdown']}")
    
    print("\nController test complete!")
    print(f"Total state changes: {controller.state_changes}")
