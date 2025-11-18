"""
LumaSense Hardware Simulator
Simulates PIR, mmWave, and Lux sensors
"""

import random
import time
from datetime import datetime

class PIRSensor:
    """Simulates HC-SR501 PIR Motion Sensor"""
    
    def __init__(self):
        self.name = "PIR Motion Sensor"
        self.detection_range = 7.0  # meters
        self.detection_angle = 120  # degrees
        self.last_detection_time = 0
        self.cooldown = 3  # seconds
        
    def read(self, person_distance=None, person_moving=False):
        """
        Simulates PIR sensor reading
        person_distance: distance of person in meters (None = no person)
        person_moving: True if person is moving
        Returns: True if motion detected, False otherwise
        """
        current_time = time.time()
        
        # No person present
        if person_distance is None:
            return False
        
        # Person must be moving and in range for PIR to detect
        if person_moving and person_distance <= self.detection_range:
            if current_time - self.last_detection_time > self.cooldown:
                self.last_detection_time = current_time
                return True
        
        return False
    
    def get_status(self):
        """Returns sensor diagnostic info"""
        return {
            'sensor': self.name,
            'status': 'OK',
            'range': self.detection_range,
            'angle': self.detection_angle
        }


class mmWaveSensor:
    """Simulates LD2410/LD2420 24GHz mmWave Presence Sensor"""
    
    def __init__(self):
        self.name = "LD2410 mmWave Sensor"
        self.max_range = 6.0  # meters
        self.min_range = 0.75  # meters
        self.detection_angle = 60  # degrees
        self.sensitivity = 60  # percentage
        self.gates = [True] * 8  # 8 distance gates
        
    def read(self, person_distance=None):
        """
        Simulates mmWave sensor reading
        person_distance: distance of person in meters (None = no person)
        Returns: True if presence detected, False otherwise
        """
        # No person present
        if person_distance is None:
            return False
        
        # Check if person is within configured range
        if self.min_range <= person_distance <= self.max_range:
            # Add small random noise to simulate real sensor
            detection_certainty = random.uniform(0.85, 1.0)
            threshold = (100 - self.sensitivity) / 100
            return detection_certainty > threshold
        
        return False
    
    def configure_gates(self, max_distance):
        """Configure detection zones"""
        self.max_range = max_distance
        
    def get_status(self):
        """Returns sensor diagnostic info"""
        return {
            'sensor': self.name,
            'status': 'OK',
            'range': f"{self.min_range}-{self.max_range}m",
            'sensitivity': self.sensitivity
        }


class LuxSensor:
    """Simulates BH1750 Ambient Light Sensor"""
    
    def __init__(self):
        self.name = "BH1750 Lux Sensor"
        self.min_lux = 1
        self.max_lux = 65535
        self.resolution = 1  # lux
        self.base_ambient_lux = 200  # Base room lighting
        
    def read(self, time_of_day, room_light_brightness=0):
        """
        Simulates lux sensor reading
        time_of_day: hour (0-23)
        room_light_brightness: 0-100 percentage
        Returns: ambient light level in lux
        """
        # Simulate natural daylight variation
        if 6 <= time_of_day < 8:
            natural_light = 100 + (time_of_day - 6) * 100  # Dawn
        elif 8 <= time_of_day < 18:
            natural_light = 300 + random.uniform(-50, 50)  # Day
        elif 18 <= time_of_day < 20:
            natural_light = 300 - (time_of_day - 18) * 100  # Dusk
        else:
            natural_light = random.uniform(5, 20)  # Night
        
        # Add artificial light contribution
        artificial_light = (room_light_brightness / 100) * 400
        
        # Total lux with small random noise
        total_lux = natural_light + artificial_light + random.uniform(-10, 10)
        
        return max(self.min_lux, min(total_lux, self.max_lux))
    
    def get_status(self):
        """Returns sensor diagnostic info"""
        return {
            'sensor': self.name,
            'status': 'OK',
            'range': f"{self.min_lux}-{self.max_lux} lux",
            'resolution': f"{self.resolution} lux"
        }


class LightActuator:
    """Simulates PWM/MOSFET LED Light Control"""
    
    def __init__(self):
        self.name = "LED Light Actuator"
        self.brightness = 0  # 0-100
        self.is_on = False
        self.fade_rate = 10  # brightness units per second
        
    def set_brightness(self, target_brightness, fade_time=0.5):
        """
        Set light brightness with optional fade
        target_brightness: 0-100
        fade_time: fade duration in seconds
        """
        target_brightness = max(0, min(100, target_brightness))
        
        if fade_time > 0:
            steps = int(fade_time * 10)  # 10 steps per second
            step_size = (target_brightness - self.brightness) / steps
            
            for _ in range(steps):
                self.brightness += step_size
                time.sleep(fade_time / steps)
        else:
            self.brightness = target_brightness
        
        self.is_on = self.brightness > 0
        
    def turn_on(self, brightness=100):
        """Turn light on to specified brightness"""
        self.set_brightness(brightness, fade_time=0.3)
        
    def turn_off(self):
        """Turn light off with fade"""
        self.set_brightness(0, fade_time=0.8)
        
    def get_status(self):
        """Returns actuator status"""
        return {
            'actuator': self.name,
            'state': 'ON' if self.is_on else 'OFF',
            'brightness': f"{self.brightness:.1f}%"
        }


class ManualSwitch:
    """Simulates physical override switch"""
    
    def __init__(self):
        self.name = "Manual Override Switch"
        self.override_active = False
        self.last_press_time = 0
        
    def press(self):
        """Simulate button press"""
        current_time = time.time()
        # Debounce: ignore presses within 0.5 seconds
        if current_time - self.last_press_time > 0.5:
            self.override_active = not self.override_active
            self.last_press_time = current_time
            return True
        return False
    
    def is_active(self):
        """Check if override is active"""
        return self.override_active
    
    def clear(self):
        """Clear override"""
        self.override_active = False


# Test the simulator
if __name__ == "__main__":
    print("=== LumaSense Hardware Simulator Test ===\n")
    
    # Create sensors
    pir = PIRSensor()
    mmwave = mmWaveSensor()
    lux = LuxSensor()
    light = LightActuator()
    switch = ManualSwitch()
    
    print("1. Testing PIR Sensor:")
    print(f"   Motion detected (person moving, 5m): {pir.read(5, True)}")
    print(f"   Motion detected (person still, 5m): {pir.read(5, False)}")
    print(f"   Status: {pir.get_status()}\n")
    
    print("2. Testing mmWave Sensor:")
    print(f"   Presence detected (3m): {mmwave.read(3)}")
    print(f"   Presence detected (10m): {mmwave.read(10)}")
    print(f"   Status: {mmwave.get_status()}\n")
    
    print("3. Testing Lux Sensor:")
    print(f"   Morning lux (7 AM, light off): {lux.read(7, 0):.1f}")
    print(f"   Afternoon lux (2 PM, light off): {lux.read(14, 0):.1f}")
    print(f"   Night lux (10 PM, light 50%): {lux.read(22, 50):.1f}")
    print(f"   Status: {lux.get_status()}\n")
    
    print("4. Testing Light Actuator:")
    print(f"   Turning on to 75%...")
    light.turn_on(75)
    print(f"   Status: {light.get_status()}")
    print(f"   Turning off...")
    light.turn_off()
    print(f"   Status: {light.get_status()}\n")
    
    print("5. Testing Manual Switch:")
    print(f"   Initial state: {switch.is_active()}")
    switch.press()
    print(f"   After press: {switch.is_active()}")
    switch.press()
    print(f"   After second press: {switch.is_active()}\n")
    
    print("Hardware simulator test complete!")
