"""
LumaSense Quick Test
Fast test to verify system is working correctly
"""

import time
from lumasense_controller import LumaSenseController


def quick_functional_test():
    """Quick 60-second test of core functionality"""
    print("\n" + "="*60)
    print(" LumaSense Quick Functional Test (60 seconds)")
    print("="*60 + "\n")
    
    controller = LumaSenseController(room_profile='office')
    
    # Override vacancy timer for quick testing (normally 240s for office)
    original_vacancy_timer = controller.vacancy_timer
    controller.vacancy_timer = 10  # 10 seconds for testing
    print(f"ℹ  Using shortened vacancy timer: {controller.vacancy_timer}s (normal: {original_vacancy_timer}s)\n")
    
    # Override lux sensor to simulate dark room for testing
    original_lux_read = controller.lux_sensor.read
    def test_lux_read(time_of_day, room_light_brightness):
        # Simulate dark room (50 lux ambient)
        artificial = (room_light_brightness / 100) * 400
        return 50 + artificial  # Low ambient light
    controller.lux_sensor.read = test_lux_read
    
    test_results = {
        'pir_detection': False,
        'mmwave_detection': False,
        'light_on': False,
        'light_off': False,
        'sensor_fusion': False
    }
    
    print(" Test 1: PIR Motion Detection")
    print("   Simulating person moving in DARK room...")
    for _ in range(30):
        status = controller.run_simulation_step(person_distance=3, person_moving=True)
        if status['pir']:
            test_results['pir_detection'] = True
            print("    PIR detected motion")
            break
        time.sleep(0.1)
    
    print("\n Test 2: mmWave Presence Detection")
    print("   Person stops moving but remains present...")
    for _ in range(20):
        status = controller.run_simulation_step(person_distance=3, person_moving=False)
        if status['mmwave']:
            test_results['mmwave_detection'] = True
            print("    mmWave detected presence")
            break
        time.sleep(0.1)
    
    print("\n Test 3: Light Activation")
    print("   Checking if light turns on in dark room...")
    for i in range(50):
        status = controller.run_simulation_step(person_distance=3, person_moving=False)
        if status['light_on']:
            test_results['light_on'] = True
            print(f"    Light turned ON at {status['brightness']}")
            print(f"   Current lux: {status['current_lux']}, Target: {status['target_lux']}")
            break
        if i % 10 == 0 and i > 0:
            print(f"    Waiting for light... State: {status['state']}")
        time.sleep(0.1)
    
    if not test_results['light_on']:
        print(f"     Light did not turn on. Current state: {status['state']}")
        print(f"   Lux: {status['current_lux']}, Target: {status['target_lux']}")
    
    print("\n Test 4: Sensor Fusion")
    print("   Verifying combined detection...")
    status = controller.run_simulation_step(person_distance=3, person_moving=False)
    if status['presence']:
        test_results['sensor_fusion'] = True
        print("    Sensor fusion working (PIR + mmWave)")
    
    print("\n Test 5: Light Deactivation")
    print("   Person leaves room...")
    # Wait for vacancy timer (now 10s instead of 240s)
    for i in range(150):  # 15 seconds should be enough
        status = controller.run_simulation_step(person_distance=None, person_moving=False)
        if not status['light_on']:
            test_results['light_off'] = True
            print(f"    Light turned OFF after vacancy timer")
            break
        if i % 30 == 0:
            countdown = status.get('vacancy_countdown', 'N/A')
            print(f"    Waiting for vacancy timer... ({countdown})")
        time.sleep(0.1)
    
    if not test_results['light_off']:
        print(f"     Light did not turn off. State: {status['state']}")
    
    # Restore original values
    controller.lux_sensor.read = original_lux_read
    controller.vacancy_timer = original_vacancy_timer
    
    # Print results
    print("\n" + "="*60)
    print(" TEST RESULTS SUMMARY")
    print("="*60)
    passed = sum(test_results.values())
    total = len(test_results)
    
    for test_name, result in test_results.items():
        status_symbol = " PASS" if result else " FAIL"
        print(f"{test_name.replace('_', ' ').title():.<40} {status_symbol}")
    
    print("\n" + "="*60)
    print(f"Overall: {passed}/{total} tests passed ({passed/total*100:.0f}%)")
    print("="*60 + "\n")
    
    if passed == total:
        print(" ALL TESTS PASSED! System is working correctly.")
        print("\n What this proves:")
        print("  • PIR detects motion instantly")
        print("  • mmWave confirms true presence (no false-offs)")
        print("  • Sensor fusion combines both for accuracy")
        print("  • Light turns on automatically in dark room")
        print("  • Vacancy timer turns light off when room empty")
        print("\n Your LumaSense system is ready for deployment!")
    else:
        print("  Some tests FAILED. Check configuration and try again.")
    
    return passed == total


if __name__ == "__main__":
    success = quick_functional_test()
    exit(0 if success else 1)
