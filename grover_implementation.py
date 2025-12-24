"""
Grover's Algorithm - IBM Quantum Hardware Execution
===================================================
This script runs Grover's algorithm on real IBM Quantum hardware
and compares results with simulator performance.

Prerequisites:
    pip install qiskit qiskit-ibm-runtime matplotlib

Setup:
    1. Create account at https://quantum.ibm.com
    2. Get API token from account settings
    3. Set token: QiskitRuntimeService.save_account(channel="ibm_quantum_platform", token="YOUR_TOKEN")
"""

from qiskit import QuantumCircuit, transpile
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime
import json
from typing import Dict
import time

# Import from our main implementation
import sys
sys.path.append('.')


# ============================================================================
# IBM QUANTUM SETUP
# ============================================================================

def setup_ibm_quantum(token: str = None) -> QiskitRuntimeService:
    """
    Setup connection to IBM Quantum services.
    
    Args:
        token: IBM Quantum API token (if not already saved)
    
    Returns:
        QiskitRuntimeService instance
    """
    if token:
        # Save token (only needed once)
        QiskitRuntimeService.save_account(
            channel="ibm_quantum_platform", 
            token="ao2r50ExKym4Drupnr3yPH9lzBg7aEeyVradTuwQ1EXY",
            overwrite=True
        )
        print("✓ API token saved successfully")
    
    # Load service
    try:
        service = QiskitRuntimeService(channel="ibm_quantum_platform")
        print("✓ Connected to IBM Quantum")
        return service
    except Exception as e:
        print(f"✗ Error connecting to IBM Quantum: {e}")
        print("\nPlease set your API token:")
        print("  QiskitRuntimeService.save_account(channel='ibm_quantum_platform', token='YOUR_TOKEN')")
        raise


def list_available_backends(service: QiskitRuntimeService):
    """List all available quantum backends with their status."""
    print("\n" + "="*80)
    print("AVAILABLE QUANTUM BACKENDS")
    print("="*80)
    
    backends = service.backends()
    
    for backend in backends:
        status = backend.status()
        config = backend.configuration()
        
        print(f"\n{backend.name}")
        print(f"  Qubits: {config.n_qubits}")
        print(f"  Operational: {status.operational}")
        print(f"  Pending jobs: {status.pending_jobs}")
        
        if hasattr(config, 'simulator'):
            print(f"  Type: Simulator")
        else:
            print(f"  Type: Real quantum hardware")


def select_best_backend(service: QiskitRuntimeService, 
                       min_qubits: int = 3) -> any:
    """
    Automatically select the best available backend.
    
    Prioritizes:
    1. Operational status
    2. Lowest queue
    3. Most qubits available
    """
    backends = service.backends(
        filters=lambda x: x.configuration().n_qubits >= min_qubits 
                         and x.status().operational
    )
    
    if not backends:
        print("No suitable backends found. Using simulator.")
        return service.backend("ibmq_qasm_simulator")
    
    # Sort by pending jobs (prefer less busy)
    backends_sorted = sorted(backends, 
                            key=lambda x: x.status().pending_jobs)
    
    selected = backends_sorted[0]
    print(f"\n✓ Auto-selected backend: {selected.name}")
    print(f"  Qubits: {selected.configuration().n_qubits}")
    print(f"  Pending jobs: {selected.status().pending_jobs}")
    
    return selected


# ============================================================================
# HARDWARE EXECUTION
# ============================================================================

def run_on_hardware(circuit: QuantumCircuit, 
                   backend: any,
                   shots: int = 1024,
                   optimization_level: int = 3) -> Dict:
    """
    Execute circuit on real quantum hardware.
    
    Args:
        circuit: Quantum circuit to execute
        backend: IBM Quantum backend
        shots: Number of measurement shots
        optimization_level: Transpiler optimization (0-3, higher = more optimized)
    
    Returns:
        Dictionary with results and metadata
    """
    print(f"\n{'='*80}")
    print(f"EXECUTING ON: {backend.name}")
    print(f"{'='*80}")
    
    # Get backend properties for transpilation
    print("\nTranspiling circuit for hardware...")
    
    # Create optimized pass manager
    pm = generate_preset_pass_manager(
        optimization_level=optimization_level, 
        backend=backend
    )
    
    # Transpile circuit
    transpiled_circuit = pm.run(circuit)
    
    # Show transpilation results
    print(f"  Original gates: {circuit.count_ops()}")
    print(f"  Transpiled gates: {transpiled_circuit.count_ops()}")
    print(f"  Original depth: {circuit.depth()}")
    print(f"  Transpiled depth: {transpiled_circuit.depth()}")
    
    # Submit job
    print(f"\nSubmitting job with {shots} shots...")
    print("(This may take several minutes depending on queue...)")
    
    start_time = time.time()
    
    # Use Sampler primitive for execution
    sampler = Sampler(backend)
    job = sampler.run([transpiled_circuit], shots=shots)
    
    # Wait for completion with status updates
    print(f"Job ID: {job.job_id()}")
    
    while job.status() not in ['DONE', 'ERROR', 'CANCELLED']:
        status = job.status()
        print(f"  Status: {status}", end='\r')
        time.sleep(5)
    
    end_time = time.time()
    execution_time = end_time - start_time
    
    if job.status() == 'DONE':
        print(f"\n✓ Job completed in {execution_time:.1f} seconds")
    else:
        print(f"\n✗ Job failed with status: {job.status()}")
        return None
    
    # Get results
    result = job.result()
    
    # Extract counts from result
    pub_result = result[0]
    counts_dict = pub_result.data.meas.get_counts()
    
    return {
        'counts': counts_dict,
        'shots': shots,
        'backend': backend.name,
        'execution_time': execution_time,
        'job_id': job.job_id(),
        'transpiled_circuit': transpiled_circuit,
        'optimization_level': optimization_level
    }


# ============================================================================
# HARDWARE-SPECIFIC ANALYSIS
# ============================================================================

def analyze_hardware_performance(hardware_results: Dict, 
                                simulator_results: Dict,
                                target_state: int,
                                num_qubits: int) -> Dict:
    """
    Compare hardware vs simulator performance with detailed metrics.
    """
    hw_counts = hardware_results['counts']
    sim_counts = simulator_results['counts']
    shots = hardware_results['shots']
    
    target_binary = format(target_state, f'0{num_qubits}b')[::-1]
    
    # Success rates
    hw_success = hw_counts.get(target_binary, 0)
    sim_success = sim_counts.get(target_binary, 0)
    
    hw_success_rate = (hw_success / shots) * 100
    sim_success_rate = (sim_success / shots) * 100
    
    # Calculate fidelity (similarity between distributions)
    all_states = set(list(hw_counts.keys()) + list(sim_counts.keys()))
    
    fidelity_sum = 0
    for state in all_states:
        hw_prob = hw_counts.get(state, 0) / shots
        sim_prob = sim_counts.get(state, 0) / shots
        fidelity_sum += np.sqrt(hw_prob * sim_prob)
    
    fidelity = fidelity_sum ** 2
    
    # Error metrics
    error_rate = 100 - hw_success_rate
    
    # Gate error contribution (estimate)
    transpiled = hardware_results['transpiled_circuit']
    cnot_count = transpiled.count_ops().get('cx', 0)
    
    analysis = {
        'hardware_success_rate': hw_success_rate,
        'simulator_success_rate': sim_success_rate,
        'fidelity': fidelity * 100,
        'error_rate': error_rate,
        'gate_count': sum(transpiled.count_ops().values()),
        'cnot_count': cnot_count,
        'circuit_depth': transpiled.depth(),
        'execution_time': hardware_results['execution_time'],
        'backend': hardware_results['backend']
    }
    
    return analysis


def print_hardware_comparison(analysis: Dict, target_state: int):
    """Pretty print hardware vs simulator comparison."""
    print(f"\n{'='*80}")
    print("HARDWARE vs SIMULATOR COMPARISON")
    print(f"{'='*80}")
    print(f"Target state: |{target_state}⟩")
    print(f"Backend: {analysis['backend']}")
    print(f"\n{'Metric':<35} {'Simulator':<15} {'Hardware':<15} {'Difference':<15}")
    print(f"{'-'*80}")
    
    sim_rate = analysis['simulator_success_rate']
    hw_rate = analysis['hardware_success_rate']
    diff = hw_rate - sim_rate
    
    print(f"{'Success rate':<35} {sim_rate:>6.2f}%      {hw_rate:>6.2f}%      "
          f"{diff:+.2f}%")
    print(f"{'Fidelity':<35} {'100.00%':<15} {analysis['fidelity']:>6.2f}%")
    print(f"{'Error rate':<35} {'~0.00%':<15} {analysis['error_rate']:>6.2f}%")
    print(f"\n{'Circuit Metrics':}")
    print(f"{'  Total gates':<35} {analysis['gate_count']}")
    print(f"{'  CNOT gates':<35} {analysis['cnot_count']}")
    print(f"{'  Circuit depth':<35} {analysis['circuit_depth']}")
    print(f"{'  Execution time':<35} {analysis['execution_time']:.1f}s")
    print(f"{'='*80}\n")


# ============================================================================
# VISUALIZATION
# ============================================================================

def visualize_hardware_comparison(simulator_results: Dict,
                                 hardware_results: Dict,
                                 target_state: int,
                                 num_qubits: int,
                                 analysis: Dict):
    """Create comprehensive hardware vs simulator visualization."""
    fig = plt.figure(figsize=(16, 10))
    gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
    
    fig.suptitle(f"Grover's Algorithm: Hardware vs Simulator\n"
                 f"Backend: {hardware_results['backend']}", 
                 fontsize=16, fontweight='bold')
    
    # Plot 1: Simulator results
    ax1 = fig.add_subplot(gs[0, 0])
    sim_counts = simulator_results['counts']
    states = sorted(sim_counts.keys())
    values_sim = [sim_counts[s] for s in states]
    target_binary = format(target_state, f'0{num_qubits}b')[::-1]
    
    colors = ['green' if s == target_binary else 'blue' for s in states]
    ax1.bar(range(len(states)), values_sim, color=colors, alpha=0.7)
    ax1.set_xticks(range(len(states)))
    ax1.set_xticklabels(states, rotation=45, ha='right', fontsize=8)
    ax1.set_ylabel('Counts')
    ax1.set_title('Ideal Simulator')
    ax1.grid(axis='y', alpha=0.3)
    
    # Plot 2: Hardware results
    ax2 = fig.add_subplot(gs[0, 1])
    hw_counts = hardware_results['counts']
    values_hw = [hw_counts.get(s, 0) for s in states]
    
    colors_hw = ['orange' if s == target_binary else 'red' for s in states]
    ax2.bar(range(len(states)), values_hw, color=colors_hw, alpha=0.7)
    ax2.set_xticks(range(len(states)))
    ax2.set_xticklabels(states, rotation=45, ha='right', fontsize=8)
    ax2.set_ylabel('Counts')
    ax2.set_title(f'Hardware: {hardware_results["backend"]}')
    ax2.grid(axis='y', alpha=0.3)
    
    # Plot 3: Success rate comparison
    ax3 = fig.add_subplot(gs[0, 2])
    categories = ['Simulator', 'Hardware']
    success_rates = [
        analysis['simulator_success_rate'],
        analysis['hardware_success_rate']
    ]
    bars = ax3.bar(categories, success_rates, color=['green', 'orange'], alpha=0.7)
    ax3.set_ylabel('Success Rate (%)')
    ax3.set_title('Success Rate Comparison')
    ax3.set_ylim([0, 100])
    ax3.grid(axis='y', alpha=0.3)
    
    for bar in bars:
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.1f}%', ha='center', va='bottom', fontweight='bold')
    
    # Plot 4: Circuit metrics
    ax4 = fig.add_subplot(gs[1, :])
    metrics = ['Total Gates', 'CNOT Gates', 'Circuit Depth']
    values = [analysis['gate_count'], analysis['cnot_count'], 
              analysis['circuit_depth']]
    
    bars = ax4.barh(metrics, values, color=['purple', 'blue', 'teal'], alpha=0.7)
    ax4.set_xlabel('Count')
    ax4.set_title('Transpiled Circuit Complexity')
    ax4.grid(axis='x', alpha=0.3)
    
    for bar, val in zip(bars, values):
        width = bar.get_width()
        ax4.text(width, bar.get_y() + bar.get_height()/2.,
                f' {int(val)}', ha='left', va='center', fontweight='bold')
    
    # Plot 5: Error analysis
    ax5 = fig.add_subplot(gs[2, 0])
    error_types = ['Target\nError', 'Distribution\nFidelity']
    error_values = [
        analysis['error_rate'],
        100 - analysis['fidelity']
    ]
    
    ax5.bar(error_types, error_values, color=['red', 'orange'], alpha=0.7)
    ax5.set_ylabel('Error (%)')
    ax5.set_title('Error Metrics')
    ax5.grid(axis='y', alpha=0.3)
    
    # Plot 6: Key insights text
    ax6 = fig.add_subplot(gs[2, 1:])
    ax6.axis('off')
    
    insights = f"""
    KEY FINDINGS:
    
    Backend: {hardware_results['backend']}
    Execution Time: {analysis['execution_time']:.1f}s
    Job ID: {hardware_results['job_id']}
    
    Success Rate:
      • Simulator: {analysis['simulator_success_rate']:.2f}%
      • Hardware: {analysis['hardware_success_rate']:.2f}%
      • Difference: {analysis['hardware_success_rate'] - analysis['simulator_success_rate']:+.2f}%
    
    Fidelity: {analysis['fidelity']:.2f}%
    (How similar hardware distribution is to ideal)
    
    Gate Errors:
      • Total gates: {analysis['gate_count']}
      • CNOT gates: {analysis['cnot_count']} (most error-prone)
      • Circuit depth: {analysis['circuit_depth']}
    
    OBSERVATIONS:
    • Hardware noise reduces success probability
    • Still significantly better than random ({100/2**num_qubits:.1f}%)
    • Demonstrates quantum advantage despite errors
    """
    
    ax6.text(0.05, 0.5, insights, fontsize=10, family='monospace',
             verticalalignment='center', fontweight='normal')
    
    return fig


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """
    Main execution: Run Grover's on IBM Quantum hardware and compare.
    """
    print("\n" + "="*80)
    print("GROVER'S ALGORITHM - IBM QUANTUM HARDWARE EXECUTION")
    print("="*80 + "\n")
    
    # Setup (uncomment and add your token for first run)
    # service = setup_ibm_quantum(token="YOUR_IBM_QUANTUM_TOKEN_HERE")
    
    # Or if token already saved:
    service = setup_ibm_quantum()
    
    # List available backends
    list_available_backends(service)
    
    # Select backend
    backend = select_best_backend(service, min_qubits=3)
    
    # Configuration
    num_qubits = 3
    target_state = 5
    shots = 1024
    
    # Import circuit builder from main implementation
    from grover_algorithm import grover_algorithm, run_simulation
    
    # Build circuit
    print(f"\nBuilding Grover circuit for {num_qubits} qubits, target |{target_state}⟩")
    circuit = grover_algorithm(num_qubits, target_state)
    
    # First run on simulator for comparison
    print("\nRunning on ideal simulator first...")
    simulator_results = run_simulation(circuit, shots)
    
    # Run on hardware
    hardware_results = run_on_hardware(circuit, backend, shots, optimization_level=3)
    
    if hardware_results is None:
        print("Hardware execution failed. Exiting.")
        return
    
    # Analyze
    analysis = analyze_hardware_performance(
        hardware_results, 
        simulator_results,
        target_state,
        num_qubits
    )
    
    # Print comparison
    print_hardware_comparison(analysis, target_state)
    
    # Visualize
    print("Generating comparison visualizations...")
    fig = visualize_hardware_comparison(
        simulator_results,
        hardware_results,
        target_state,
        num_qubits,
        analysis
    )
    
    # Save results
    filename = f"grover_hardware_{hardware_results['backend']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    print(f"Saved visualization to '{filename}'")
    
    # Save data
    results_data = {
        'timestamp': datetime.now().isoformat(),
        'configuration': {
            'num_qubits': num_qubits,
            'target_state': target_state,
            'shots': shots,
            'backend': hardware_results['backend']
        },
        'simulator_results': {
            'counts': simulator_results['counts'],
            'backend': 'aer_simulator'
        },
        'hardware_results': {
            'counts': hardware_results['counts'],
            'backend': hardware_results['backend'],
            'job_id': hardware_results['job_id'],
            'execution_time': hardware_results['execution_time']
        },
        'analysis': analysis
    }
    
    json_filename = f"grover_hardware_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(json_filename, 'w') as f:
        json.dump(results_data, f, indent=2)
    print(f"Saved detailed results to '{json_filename}'")
    
    plt.show()
    
    print("\n" + "="*80)
    print("HARDWARE EXECUTION COMPLETE")
    print("="*80 + "\n")


if __name__ == "__main__":
    main()