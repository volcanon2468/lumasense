"""
LumaSense Simulation Scenarios
Different test scenarios to validate system behavior
"""

import time
import random
import math
from datetime import datetime, timedelta
from lumasense_controller import LumaSenseController
import config


class SimulationScenario:
    """Base class for simulation scenarios"""
    
    def __init__(self, controller, duration=60):
        self.controller = controller
        self.duration = duration  # seconds
        self.data_log = []
        self.time_step = 1.0 / config.CONTROL_LOOP_RATE  # 0.1 seconds
        
    def run(self):
        """Override this method in subclasses"""
        raise NotImplementedError
    
    def log_data(self, timestamp, status, person_distance, person_moving):
        """Log data point"""
        self.data_log.append({
            'timestamp': timestamp,
            'state': status['state'],
            'brightness': float(status['brightness'].replace('%', '')),
            'current_lux': float(status['current_lux']),
            'target_lux': float(status['target_lux']),
            'light_on': status['light_on'],
            'presence': status['presence'],
            'person_distance': person_distance,
            'person_moving': person_moving,
            'pir': status['pir'],
            'mmwave': status['mmwave']
        })
    
    def get_results(self):
        """Return collected data"""
        return self.data_log
    
    def print_summary(self):
        """Print scenario summary"""
        if not self.data_log:
            print("No data collected")
            return
        
        total_points = len(self.data_log)
        light_on_count = sum(1 for d in self.data_log if d['light_on'])
        on_percentage = (light_on_count / total_points) * 100
        
        avg_brightness = sum(d['brightness'] for d in self.data_log) / total_points
        
        print(f"\n=== Scenario Summary ===")
        print(f"Duration: {self.duration}s")
        print(f"Data points: {total_points}")
        print(f"Light ON: {on_percentage:.1f}% of time")
        print(f"Average brightness: {avg_brightness:.1f}%")
        print(f"State changes: {self.controller.state_changes}")


class Scenario1_EntryAndExit(SimulationScenario):
    """Test basic entry and exit with proper detection"""
    
    def __init__(self, controller):
        super().__init__(controller, duration=120)  # 2 minutes
        self.name = "Entry and Exit Test"
        
    def run(self):
        print(f"\n{'='*50}")
        print(f"Running: {self.name}")
        print(f"{'='*50}")
        print("Description: Person enters, stays for 30s, then leaves")
        print("Expected: Light turns on quickly, stays on, turns off after vacancy timer\n")
        
        # Force dark room for testing
        original_lux_read = self.controller.lux_sensor.read
        def dark_room_lux(time_of_day, room_light_brightness):
            artificial = (room_light_brightness / 100) * 400
            return 50 + artificial
        self.controller.lux_sensor.read = dark_room_lux
        
        # Shorten vacancy timer for faster testing
        original_vacancy = self.controller.vacancy_timer
        self.controller.vacancy_timer = 10
        
        start_time = time.time()
        elapsed = 0
        
        while elapsed < self.duration:
            current_time = time.time()
            elapsed = current_time - start_time
            
            # Define person behavior based on timeline
            if elapsed < 5:  # 0-5s: Person approaching and entering
                person_distance = 5 - elapsed  # Moving closer
                person_moving = True
                if elapsed < 1:
                    print(f"[{elapsed:.1f}s] Person entering room...")
                
            elif elapsed < 35:  # 5-35s: Person present and still
                person_distance = 2.5  # Sitting at desk
                person_moving = False
                if elapsed < 6:
                    print(f"[{elapsed:.1f}s] Person seated, working...")
                
            elif elapsed < 40:  # 35-40s: Person leaving
                person_distance = elapsed - 32  # Moving away
                person_moving = True
                if elapsed < 36:
                    print(f"[{elapsed:.1f}s] Person leaving room...")
                
            else:  # 40s+: Room empty
                person_distance = None
                person_moving = False
                if elapsed < 41:
                    print(f"[{elapsed:.1f}s] Room empty, waiting for vacancy timer...")
            
            # Run controller
            status = self.controller.run_simulation_step(person_distance, person_moving)
            
            # Log data
            self.log_data(elapsed, status, person_distance, person_moving)
            
            # Print periodic updates
            if int(elapsed * 10) % 50 == 0:  # Every 5 seconds
                print(f"[{elapsed:.1f}s] State: {status['state']}, Light: {status['brightness']}, Lux: {status['current_lux']}")
            
            time.sleep(self.time_step)
        
        # Restore
        self.controller.lux_sensor.read = original_lux_read
        self.controller.vacancy_timer = original_vacancy
        
        self.print_summary()
        return self.data_log


class Scenario2_StillPresence(SimulationScenario):
    """Test that light stays on during still presence (critical test)"""
    
    def __init__(self, controller):
        super().__init__(controller, duration=1800)  # 30 minutes
        self.name = "Still Presence Test (30 min)"
        
    def run(self):
        print(f"\n{'='*50}")
        print(f"Running: {self.name}")
        print(f"{'='*50}")
        print("Description: Person sits still for 30 minutes (reading/typing)")
        print("Expected: NO false-offs, light remains on entire time\n")
        
        # CRITICAL: Force dark room so light turns on
        original_lux_read = self.controller.lux_sensor.read
        def dark_room_lux(time_of_day, room_light_brightness):
            artificial = (room_light_brightness / 100) * 400
            return 50 + artificial  # Dark room
        self.controller.lux_sensor.read = dark_room_lux
        
        start_time = time.time()
        elapsed = 0
        false_offs = 0
        light_turned_on = False
        
        while elapsed < self.duration:
            current_time = time.time()
            elapsed = current_time - start_time
            
            # Person enters and sits still entire time
            if elapsed < 3:  # First 3 seconds: entering
                person_distance = 3
                person_moving = True
            else:  # Rest of time: sitting still
                person_distance = 2.5
                person_moving = False
            
            # Run controller
            status = self.controller.run_simulation_step(person_distance, person_moving)
            
            # Log data
            self.log_data(elapsed, status, person_distance, person_moving)
            
            # Track if light ever turned on
            if status['light_on']:
                light_turned_on = True
            
            # Check for false-offs (light turning off while person present)
            if elapsed > 10 and not status['light_on'] and light_turned_on:
                false_offs += 1
                if false_offs == 1 or false_offs % 600 == 0:  # Print first and every 60s
                    print(f"  FALSE OFF detected at {elapsed:.1f}s!")
            
            # Print periodic updates
            if int(elapsed) % 60 == 0 and elapsed > 0:  # Every minute
                print(f"[{int(elapsed/60)} min] Still present - State: {status['state']}, Light: {status['brightness']}")
            
            time.sleep(self.time_step)
        
        # Restore
        self.controller.lux_sensor.read = original_lux_read
        
        self.print_summary()
        print(f"\n FALSE OFFS DETECTED: {false_offs}")
        print(f" Light ever turned on: {light_turned_on}")
        print(f" Test {'PASSED' if false_offs == 0 and light_turned_on else 'FAILED'}")
        
        return self.data_log


class Scenario3_DaylightAdaptation(SimulationScenario):
    """Test daylight harvesting with changing ambient light"""
    
    def __init__(self, controller):
        super().__init__(controller, duration=180)  # 3 minutes
        self.name = "Daylight Harvesting Test"
        
    def run(self):
        print(f"\n{'='*50}")
        print(f"Running: {self.name}")
        print(f"{'='*50}")
        print("Description: Simulate cloud cover changing ambient light")
        print("Expected: Brightness adjusts smoothly to maintain target lux\n")
        
        start_time = time.time()
        elapsed = 0
        
        # Override lux sensor to simulate changing daylight
        original_read = self.controller.lux_sensor.read
        
        def simulated_daylight_read(time_of_day, room_light_brightness):
            # Simulate clouds passing: sine wave variation
            natural_variation = 200 + 150 * abs(math.sin(elapsed / 20))
            artificial = (room_light_brightness / 100) * 400
            return natural_variation + artificial + random.uniform(-5, 5)
        
        self.controller.lux_sensor.read = simulated_daylight_read
        
        person_distance = 2.5  # Person present entire time
        person_moving = False
        
        print(f"[{elapsed:.1f}s] Person enters and sits...")
        
        while elapsed < self.duration:
            current_time = time.time()
            elapsed = current_time - start_time
            
            # First 5 seconds: person entering
            if elapsed < 5:
                person_moving = True
            else:
                person_moving = False
            
            # Run controller
            status = self.controller.run_simulation_step(person_distance, person_moving)
            
            # Log data
            self.log_data(elapsed, status, person_distance, person_moving)
            
            # Print updates every 10 seconds - FIX: convert strings to float
            if int(elapsed * 10) % 100 == 0:
                current_lux = float(status['current_lux'])
                target_lux = float(status['target_lux'])
                brightness = status['brightness']  # Already has %
                print(f"[{elapsed:.1f}s] Lux: {current_lux:.0f} -> Target: {target_lux:.0f}, Brightness: {brightness}")
            
            time.sleep(self.time_step)
        
        # Restore original function
        self.controller.lux_sensor.read = original_read
        
        self.print_summary()
        
        # Check brightness stability
        brightness_changes = 0
        for i in range(1, len(self.data_log)):
            if abs(self.data_log[i]['brightness'] - self.data_log[i-1]['brightness']) > 10:
                brightness_changes += 1
        
        print(f"Large brightness changes (>10%): {brightness_changes}")
        print(f" Smooth adaptation: {'YES' if brightness_changes < 5 else 'NO'}")
        
        return self.data_log


class Scenario4_ManualOverride(SimulationScenario):
    """Test manual override functionality"""
    
    def __init__(self, controller):
        super().__init__(controller, duration=90)  # 1.5 minutes
        self.name = "Manual Override Test"
        
    def run(self):
        print(f"\n{'='*50}")
        print(f"Running: {self.name}")
        print(f"{'='*50}")
        print("Description: User activates manual override, then leaves room")
        print("Expected: Override holds light on even when room empty, auto-clears on vacancy\n")
        
        # Dark room
        original_lux_read = self.controller.lux_sensor.read
        def dark_room_lux(time_of_day, room_light_brightness):
            artificial = (room_light_brightness / 100) * 400
            return 50 + artificial
        self.controller.lux_sensor.read = dark_room_lux
        
        # Shorter vacancy for testing
        original_vacancy = self.controller.vacancy_timer
        self.controller.vacancy_timer = 10
        
        start_time = time.time()
        elapsed = 0
        
        while elapsed < self.duration:
            current_time = time.time()
            elapsed = current_time - start_time
            
            # Timeline
            if elapsed < 5:  # 0-5s: Person enters
                person_distance = 3
                person_moving = True
                
            elif elapsed < 20:  # 5-20s: Person present
                person_distance = 2.5
                person_moving = False
                
                # Activate override at 10s
                if 9.5 < elapsed < 10.5:
                    print(f"[{elapsed:.1f}s]  User presses manual override button!")
                    self.controller.manual_switch.press()
                
            else:  # 20s+: Person leaves
                person_distance = None
                person_moving = False
                if elapsed < 21:
                    print(f"[{elapsed:.1f}s] Person leaves room (override still active)...")
            
            # Run controller
            status = self.controller.run_simulation_step(person_distance, person_moving)
            
            # Log data
            self.log_data(elapsed, status, person_distance, person_moving)
            
            # Print updates
            if int(elapsed * 10) % 50 == 0:
                override_status = " OVERRIDE" if status['override'] else "AUTO"
                print(f"[{elapsed:.1f}s] {override_status} | State: {status['state']}, Light: {status['brightness']}")
            
            time.sleep(self.time_step)
        
        # Restore
        self.controller.lux_sensor.read = original_lux_read
        self.controller.vacancy_timer = original_vacancy
        
        self.print_summary()
        return self.data_log


class Scenario5_MultipleEntries(SimulationScenario):
    """Test repeated entries and exits"""
    
    def __init__(self, controller):
        super().__init__(controller, duration=300)  # 5 minutes
        self.name = "Multiple Entries Test"
        
    def run(self):
        print(f"\n{'='*50}")
        print(f"Running: {self.name}")
        print(f"{'='*50}")
        print("Description: Person enters/exits 5 times with varying durations")
        print("Expected: Reliable detection each time, proper vacancy handling\n")
        
        # Dark room
        original_lux_read = self.controller.lux_sensor.read
        def dark_room_lux(time_of_day, room_light_brightness):
            artificial = (room_light_brightness / 100) * 400
            return 50 + artificial
        self.controller.lux_sensor.read = dark_room_lux
        
        # Shorter vacancy
        original_vacancy = self.controller.vacancy_timer
        self.controller.vacancy_timer = 15
        
        start_time = time.time()
        elapsed = 0
        
        # Define entry/exit patterns
        patterns = [
            (0, 20, True),    # 0-20s: present
            (20, 40, False),  # 20-40s: absent
            (40, 70, True),   # 40-70s: present
            (70, 120, False), # 70-120s: absent
            (120, 140, True), # 120-140s: present
            (140, 180, False),# 140-180s: absent
            (180, 230, True), # 180-230s: present
            (230, 260, False),# 230-260s: absent
            (260, 280, True), # 260-280s: present
            (280, 300, False) # 280-300s: absent
        ]
        
        while elapsed < self.duration:
            current_time = time.time()
            elapsed = current_time - start_time
            
            # Determine current pattern
            person_distance = None
            person_moving = False
            
            for start, end, present in patterns:
                if start <= elapsed < end:
                    if present:
                        # During first 2 seconds of presence: moving
                        if elapsed - start < 2:
                            person_distance = 3
                            person_moving = True
                        else:
                            person_distance = 2.5
                            person_moving = False
                    break
            
            # Run controller
            status = self.controller.run_simulation_step(person_distance, person_moving)
            
            # Log data
            self.log_data(elapsed, status, person_distance, person_moving)
            
            # Print state changes
            if int(elapsed * 10) % 100 == 0:
                presence_str = "👤 PRESENT" if person_distance else "🚪 ABSENT"
                print(f"[{elapsed:.1f}s] {presence_str} | State: {status['state']}, Light: {status['light_on']}")
            
            time.sleep(self.time_step)
        
        # Restore
        self.controller.lux_sensor.read = original_lux_read
        self.controller.vacancy_timer = original_vacancy
        
        self.print_summary()
        return self.data_log


# Main test runner
def run_all_scenarios():
    """Run all test scenarios sequentially"""
    print("\n" + "="*60)
    print(" LumaSense Complete Simulation Test Suite")
    print("="*60)
    
    results = {}
    
    # Scenario 1: Basic Entry/Exit
    print("\n\n TEST 1/5: Basic Entry and Exit")
    controller1 = LumaSenseController(room_profile='office')
    scenario1 = Scenario1_EntryAndExit(controller1)
    results['scenario1'] = scenario1.run()
    
    time.sleep(2)  # Pause between scenarios
    
    # Scenario 2: Still Presence (Critical Test)
    print("\n\n TEST 2/5: Still Presence (30 minutes)")
    controller2 = LumaSenseController(room_profile='office')
    scenario2 = Scenario2_StillPresence(controller2)
    results['scenario2'] = scenario2.run()
    
    time.sleep(2)
    
    # Scenario 3: Daylight Adaptation
    print("\n\n TEST 3/5: Daylight Harvesting")
    controller3 = LumaSenseController(room_profile='office')
    scenario3 = Scenario3_DaylightAdaptation(controller3)
    results['scenario3'] = scenario3.run()
    
    time.sleep(2)
    
    # Scenario 4: Manual Override
    print("\n\n TEST 4/5: Manual Override")
    controller4 = LumaSenseController(room_profile='office')
    scenario4 = Scenario4_ManualOverride(controller4)
    results['scenario4'] = scenario4.run()
    
    time.sleep(2)
    
    # Scenario 5: Multiple Entries
    print("\n\n TEST 5/5: Multiple Entries")
    controller5 = LumaSenseController(room_profile='office')
    scenario5 = Scenario5_MultipleEntries(controller5)
    results['scenario5'] = scenario5.run()
    
    print("\n\n" + "="*60)
    print(" All scenarios completed!")
    print("="*60)
    
    return results


if __name__ == "__main__":
    results = run_all_scenarios()
    print("\n Results saved for analysis")
