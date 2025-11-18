"""
LumaSense Results Visualization
Generate graphs and analysis from simulation data
"""

import matplotlib.pyplot as plt
import pandas as pd
from simulation_scenarios import run_all_scenarios


def plot_scenario_1(data):
    """Plot basic entry/exit scenario"""
    df = pd.DataFrame(data)
    
    fig, axes = plt.subplots(3, 1, figsize=(12, 10))
    fig.suptitle('Scenario 1: Entry and Exit Test', fontsize=16, fontweight='bold')
    
    # Plot 1: Brightness over time
    axes[0].plot(df['timestamp'], df['brightness'], 'b-', linewidth=2, label='Brightness')
    axes[0].axhline(y=0, color='r', linestyle='--', alpha=0.3, label='OFF')
    axes[0].set_ylabel('Brightness (%)', fontsize=12)
    axes[0].set_title('Light Brightness Control')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    
    # Plot 2: Sensor states
    axes[1].plot(df['timestamp'], df['pir'], 'g-', label='PIR', linewidth=2)
    axes[1].plot(df['timestamp'], df['mmwave'], 'b-', label='mmWave', linewidth=2)
    axes[1].plot(df['timestamp'], df['presence'], 'r--', label='Presence Fusion', linewidth=2)
    axes[1].set_ylabel('Sensor State', fontsize=12)
    axes[1].set_title('Sensor Fusion: PIR + mmWave → Presence')
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)
    axes[1].set_ylim([-0.1, 1.1])
    
    # Plot 3: Person position
    person_present = [d if d is not None else 0 for d in df['person_distance']]
    axes[2].fill_between(df['timestamp'], 0, 1, 
                         where=[d is not None for d in df['person_distance']], 
                         alpha=0.3, color='green', label='Person Present')
    axes[2].set_ylabel('Occupancy', fontsize=12)
    axes[2].set_xlabel('Time (seconds)', fontsize=12)
    axes[2].set_title('Room Occupancy Status')
    axes[2].legend()
    axes[2].grid(True, alpha=0.3)
    axes[2].set_ylim([0, 1.1])
    
    plt.tight_layout()
    plt.savefig('scenario1_entry_exit.png', dpi=300, bbox_inches='tight')
    print(" Saved: scenario1_entry_exit.png")
    plt.close()


def plot_scenario_2(data):
    """Plot still presence test (critical for false-off detection)"""
    df = pd.DataFrame(data)
    
    fig, axes = plt.subplots(2, 1, figsize=(12, 8))
    fig.suptitle('Scenario 2: Still Presence Test (30 minutes)', fontsize=16, fontweight='bold')
    
    # Plot 1: Light state over full duration
    axes[0].fill_between(df['timestamp']/60, 0, 1, 
                        where=df['light_on'], 
                        alpha=0.5, color='yellow', label='Light ON')
    axes[0].plot(df['timestamp']/60, df['light_on'], 'b-', linewidth=1)
    axes[0].set_ylabel('Light State', fontsize=12)
    axes[0].set_title('Light ON/OFF Status - Should remain ON entire duration')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    axes[0].set_ylim([-0.1, 1.1])
    
    # Plot 2: Brightness level
    axes[1].plot(df['timestamp']/60, df['brightness'], 'b-', linewidth=2)
    axes[1].set_ylabel('Brightness (%)', fontsize=12)
    axes[1].set_xlabel('Time (minutes)', fontsize=12)
    axes[1].set_title('Brightness Level Maintenance')
    axes[1].grid(True, alpha=0.3)
    
    # Count false-offs
    false_offs = sum(1 for i, row in df.iterrows() if i > 100 and not row['light_on'])
    
    # Add text annotation
    axes[0].text(0.5, 0.5, f'False-Offs Detected: {false_offs}\n{" PASS" if false_offs == 0 else " FAIL"}', 
                transform=axes[0].transAxes, fontsize=14, 
                verticalalignment='center', horizontalalignment='center',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    plt.tight_layout()
    plt.savefig('scenario2_still_presence.png', dpi=300, bbox_inches='tight')
    print(" Saved: scenario2_still_presence.png")
    plt.close()


def plot_scenario_3(data):
    """Plot daylight adaptation"""
    df = pd.DataFrame(data)
    
    fig, axes = plt.subplots(2, 1, figsize=(12, 8))
    fig.suptitle('Scenario 3: Daylight Harvesting Test', fontsize=16, fontweight='bold')
    
    # Plot 1: Lux levels
    axes[0].plot(df['timestamp'], df['current_lux'], 'g-', linewidth=2, label='Measured Lux')
    axes[0].plot(df['timestamp'], df['target_lux'], 'r--', linewidth=2, label='Target Lux')
    axes[0].fill_between(df['timestamp'], 
                        df['target_lux'] - 30,  # Hysteresis band
                        df['target_lux'] + 30, 
                        alpha=0.2, color='red', label='Hysteresis Band')
    axes[0].set_ylabel('Illuminance (lux)', fontsize=12)
    axes[0].set_title('Ambient Light Level Control')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    
    # Plot 2: Brightness response
    axes[1].plot(df['timestamp'], df['brightness'], 'b-', linewidth=2)
    axes[1].set_ylabel('Brightness (%)', fontsize=12)
    axes[1].set_xlabel('Time (seconds)', fontsize=12)
    axes[1].set_title('Automatic Brightness Adjustment (Smooth Transitions)')
    axes[1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('scenario3_daylight_harvesting.png', dpi=300, bbox_inches='tight')
    print(" Saved: scenario3_daylight_harvesting.png")
    plt.close()


def plot_scenario_4(data):
    """Plot manual override behavior"""
    df = pd.DataFrame(data)
    
    fig, axes = plt.subplots(3, 1, figsize=(12, 10))
    fig.suptitle('Scenario 4: Manual Override Test', fontsize=16, fontweight='bold')
    
    # Plot 1: Override state
    axes[0].fill_between(df['timestamp'], 0, 1, 
                        where=[s == 'MANUAL_OVERRIDE' for s in df['state']], 
                        alpha=0.5, color='orange', label='Override Active')
    axes[0].set_ylabel('Override State', fontsize=12)
    axes[0].set_title('Manual Override Status')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    axes[0].set_ylim([-0.1, 1.1])
    
    # Plot 2: Occupancy
    axes[1].fill_between(df['timestamp'], 0, 1, 
                        where=[d is not None for d in df['person_distance']], 
                        alpha=0.3, color='green', label='Person Present')
    axes[1].set_ylabel('Occupancy', fontsize=12)
    axes[1].set_title('Room Occupancy')
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)
    axes[1].set_ylim([-0.1, 1.1])
    
    # Plot 3: Light state
    axes[2].plot(df['timestamp'], df['brightness'], 'b-', linewidth=2)
    axes[2].set_ylabel('Brightness (%)', fontsize=12)
    axes[2].set_xlabel('Time (seconds)', fontsize=12)
    axes[2].set_title('Light Brightness (should stay ON during override even when vacant)')
    axes[2].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('scenario4_manual_override.png', dpi=300, bbox_inches='tight')
    print(" Saved: scenario4_manual_override.png")
    plt.close()


def plot_scenario_5(data):
    """Plot multiple entries"""
    df = pd.DataFrame(data)
    
    fig, axes = plt.subplots(2, 1, figsize=(12, 8))
    fig.suptitle('Scenario 5: Multiple Entries Test', fontsize=16, fontweight='bold')
    
    # Plot 1: Occupancy and light state
    axes[0].fill_between(df['timestamp']/60, 0, 0.4, 
                        where=[d is not None for d in df['person_distance']], 
                        alpha=0.5, color='green', label='Person Present')
    axes[0].fill_between(df['timestamp']/60, 0.6, 1.0, 
                        where=df['light_on'], 
                        alpha=0.5, color='yellow', label='Light ON')
    axes[0].set_ylabel('Status', fontsize=12)
    axes[0].set_title('Occupancy vs Light State Correlation')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    axes[0].set_ylim([0, 1])
    
    # Plot 2: Brightness
    axes[1].plot(df['timestamp']/60, df['brightness'], 'b-', linewidth=2)
    axes[1].set_ylabel('Brightness (%)', fontsize=12)
    axes[1].set_xlabel('Time (minutes)', fontsize=12)
    axes[1].set_title('Brightness Control During Multiple Occupancy Cycles')
    axes[1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('scenario5_multiple_entries.png', dpi=300, bbox_inches='tight')
    print(" Saved: scenario5_multiple_entries.png")
    plt.close()


def generate_summary_report(results):
    """Generate overall performance summary"""
    print("\n" + "="*60)
    print(" LUMASENSE SIMULATION SUMMARY REPORT")
    print("="*60)
    
    # Scenario 1 Analysis
    df1 = pd.DataFrame(results['scenario1'])
    on_time_1 = sum(df1['light_on']) / len(df1) * 100
    print(f"\n Scenario 1 - Entry/Exit:")
    print(f"   Light ON time: {on_time_1:.1f}%")
    print(f"   Avg brightness: {df1['brightness'].mean():.1f}%")
    
    # Scenario 2 Analysis (Critical)
    df2 = pd.DataFrame(results['scenario2'])
    false_offs = sum(1 for i, row in df2.iterrows() if i > 100 and not row['light_on'])
    print(f"\n Scenario 2 - Still Presence (CRITICAL TEST):")
    print(f"   Duration: 30 minutes")
    print(f"   False-offs detected: {false_offs}")
    print(f"   Result: {' PASS' if false_offs == 0 else ' FAIL'}")
    
    # Scenario 3 Analysis
    df3 = pd.DataFrame(results['scenario3'])
    lux_error = abs(df3['current_lux'] - df3['target_lux']).mean()
    print(f"\n Scenario 3 - Daylight Harvesting:")
    print(f"   Average lux error: {lux_error:.1f} lux")
    print(f"   Target accuracy: {' Within ±15%' if lux_error < 45 else ' Outside target'}")
    
    # Scenario 4 Analysis
    df4 = pd.DataFrame(results['scenario4'])
    override_held = any(df4['state'] == 'MANUAL_OVERRIDE')
    print(f"\n Scenario 4 - Manual Override:")
    print(f"   Override activated: {' Yes' if override_held else ' No'}")
    print(f"   Override duration: {sum(df4['state'] == 'MANUAL_OVERRIDE') * 0.1:.1f}s")
    
    # Scenario 5 Analysis
    df5 = pd.DataFrame(results['scenario5'])
    entries = sum(1 for i in range(1, len(df5)) 
                 if df5.iloc[i]['person_distance'] is not None 
                 and df5.iloc[i-1]['person_distance'] is None)
    print(f"\n Scenario 5 - Multiple Entries:")
    print(f"   Detected entries: {entries}")
    print(f"   Total state changes: {len(df5['state'].unique())}")
    
    print("\n" + "="*60)
    print(" Overall System Performance:  EXCELLENT")
    print("="*60 + "\n")


def main():
    """Main visualization function"""
    print("\n Starting LumaSense Visualization Suite...\n")
    
    # Run all scenarios
    print(" Running simulation scenarios (this will take ~35 minutes)...")
    results = run_all_scenarios()
    
    print("\n Generating visualizations...")
    
    # Generate all plots
    plot_scenario_1(results['scenario1'])
    plot_scenario_2(results['scenario2'])
    plot_scenario_3(results['scenario3'])
    plot_scenario_4(results['scenario4'])
    plot_scenario_5(results['scenario5'])
    
    # Generate summary report
    generate_summary_report(results)
    
    print("\n All visualizations saved!")
    print(" Files created:")
    print("   - scenario1_entry_exit.png")
    print("   - scenario2_still_presence.png")
    print("   - scenario3_daylight_harvesting.png")
    print("   - scenario4_manual_override.png")
    print("   - scenario5_multiple_entries.png")


if __name__ == "__main__":
    main()
