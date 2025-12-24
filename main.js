import React, { useState, useEffect } from 'react';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Play, RotateCcw, Info, Zap } from 'lucide-react';

const GroverDemo = () => {
  const [searchSpace, setSearchSpace] = useState(4);
  const [targetItem, setTargetItem] = useState(2);
  const [currentStep, setCurrentStep] = useState(0);
  const [isRunning, setIsRunning] = useState(false);
  const [measurements, setMeasurements] = useState([]);
  const [circuitView, setCircuitView] = useState('overview');
  
  const numQubits = Math.log2(searchSpace);
  const optimalIterations = Math.floor(Math.PI / 4 * Math.sqrt(searchSpace));
  
  const steps = [
    { name: 'Initial State', desc: 'All qubits in |0⟩ state' },
    { name: 'Hadamard Gates', desc: 'Create equal superposition of all states' },
    { name: 'Oracle Application', desc: `Mark the target state |${targetItem}⟩` },
    { name: 'Diffusion Operator', desc: 'Amplify target amplitude' },
    { name: 'Measurement', desc: 'Measure to find the target' }
  ];
  
  // Simulate quantum amplitudes
  const getAmplitudes = (step) => {
    const amps = Array(searchSpace).fill(0);
    
    if (step === 0) {
      amps[0] = 1;
    } else if (step === 1) {
      amps.fill(1 / Math.sqrt(searchSpace));
    } else if (step >= 2) {
      const iter = Math.floor((step - 2) / 2);
      const inOracle = (step - 2) % 2 === 0;
      
      for (let i = 0; i < searchSpace; i++) {
        const isTarget = i === targetItem;
        const theta = (2 * iter + (inOracle ? 0.5 : 1)) * Math.asin(1 / Math.sqrt(searchSpace));
        
        if (isTarget) {
          amps[i] = Math.sin(theta);
        } else {
          amps[i] = Math.cos(theta) / Math.sqrt(searchSpace - 1);
        }
      }
    }
    
    return amps;
  };
  
  const runSimulation = () => {
    setIsRunning(true);
    setCurrentStep(0);
    setMeasurements([]);
    
    let step = 0;
    const maxSteps = 2 + optimalIterations * 2;
    
    const interval = setInterval(() => {
      step++;
      setCurrentStep(step);
      
      if (step >= maxSteps) {
        clearInterval(interval);
        setIsRunning(false);
        
        // Simulate measurements
        const amps = getAmplitudes(step);
        const probs = amps.map(a => a * a);
        const results = [];
        
        for (let i = 0; i < 100; i++) {
          const rand = Math.random();
          let cumProb = 0;
          for (let j = 0; j < searchSpace; j++) {
            cumProb += probs[j];
            if (rand <= cumProb) {
              results.push(j);
              break;
            }
          }
        }
        
        const counts = Array(searchSpace).fill(0);
        results.forEach(r => counts[r]++);
        setMeasurements(counts);
      }
    }, 800);
  };
  
  const reset = () => {
    setCurrentStep(0);
    setIsRunning(false);
    setMeasurements([]);
  };
  
  const currentAmplitudes = getAmplitudes(currentStep);
  const probabilities = currentAmplitudes.map(a => a * a * 100);
  const maxProb = Math.max(...probabilities);
  
  return (
    <div className="w-full max-w-6xl mx-auto p-6 space-y-6 bg-gradient-to-br from-slate-50 to-blue-50">
      <div className="text-center space-y-2">
        <h1 className="text-4xl font-bold text-slate-800">Grover's Algorithm Explorer</h1>
        <p className="text-slate-600">Quantum search with O(√N) complexity</p>
      </div>
      
      {/* Controls */}
      <Card className="border-2 border-blue-200">
        <CardHeader className="bg-gradient-to-r from-blue-50 to-indigo-50">
          <CardTitle className="flex items-center gap-2">
            <Zap className="w-5 h-5 text-blue-600" />
            Configuration
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4 pt-6">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-semibold text-slate-700 mb-2">
                Search Space Size: {searchSpace} items ({numQubits} qubits)
              </label>
              <input
                type="range"
                min="4"
                max="8"
                step="4"
                value={searchSpace}
                onChange={(e) => {
                  setSearchSpace(parseInt(e.target.value));
                  setTargetItem(0);
                  reset();
                }}
                className="w-full"
                disabled={isRunning}
              />
            </div>
            
            <div>
              <label className="block text-sm font-semibold text-slate-700 mb-2">
                Target Item: |{targetItem}⟩
              </label>
              <input
                type="range"
                min="0"
                max={searchSpace - 1}
                value={targetItem}
                onChange={(e) => {
                  setTargetItem(parseInt(e.target.value));
                  reset();
                }}
                className="w-full"
                disabled={isRunning}
              />
            </div>
          </div>
          
          <div className="flex gap-3">
            <button
              onClick={runSimulation}
              disabled={isRunning}
              className="flex-1 bg-gradient-to-r from-blue-600 to-indigo-600 text-white px-6 py-3 rounded-lg font-semibold hover:from-blue-700 hover:to-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 transition-all"
            >
              <Play className="w-5 h-5" />
              {isRunning ? 'Running...' : 'Run Algorithm'}
            </button>
            
            <button
              onClick={reset}
              className="px-6 py-3 bg-slate-200 hover:bg-slate-300 rounded-lg font-semibold flex items-center gap-2 transition-all"
            >
              <RotateCcw className="w-5 h-5" />
              Reset
            </button>
          </div>
          
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <div className="flex items-start gap-2">
              <Info className="w-5 h-5 text-blue-600 mt-0.5" />
              <div className="text-sm text-slate-700">
                <strong>Optimal Iterations:</strong> {optimalIterations} 
                <span className="ml-2 text-slate-600">
                  (≈ π/4 × √{searchSpace} ≈ {(Math.PI / 4 * Math.sqrt(searchSpace)).toFixed(2)})
                </span>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
      
      {/* Circuit Visualization */}
      <Card className="border-2 border-indigo-200">
        <CardHeader className="bg-gradient-to-r from-indigo-50 to-purple-50">
          <div className="flex justify-between items-center">
            <CardTitle>Quantum Circuit</CardTitle>
            <div className="flex gap-2">
              <button
                onClick={() => setCircuitView('overview')}
                className={`px-4 py-2 rounded-lg text-sm font-semibold transition-all ${
                  circuitView === 'overview' 
                    ? 'bg-indigo-600 text-white' 
                    : 'bg-white text-slate-600 hover:bg-slate-100'
                }`}
              >
                Overview
              </button>
              <button
                onClick={() => setCircuitView('oracle')}
                className={`px-4 py-2 rounded-lg text-sm font-semibold transition-all ${
                  circuitView === 'oracle' 
                    ? 'bg-indigo-600 text-white' 
                    : 'bg-white text-slate-600 hover:bg-slate-100'
                }`}
              >
                Oracle Detail
              </button>
              <button
                onClick={() => setCircuitView('diffuser')}
                className={`px-4 py-2 rounded-lg text-sm font-semibold transition-all ${
                  circuitView === 'diffuser' 
                    ? 'bg-indigo-600 text-white' 
                    : 'bg-white text-slate-600 hover:bg-slate-100'
                }`}
              >
                Diffuser Detail
              </button>
            </div>
          </div>
        </CardHeader>
        <CardContent className="pt-6">
          {circuitView === 'overview' && (
            <div className="space-y-3">
              {Array(numQubits).fill(0).map((_, i) => (
                <div key={i} className="flex items-center gap-2">
                  <div className="w-16 text-sm font-mono text-slate-600">q[{i}]:</div>
                  <div className="flex-1 flex items-center gap-1">
                    <div className="w-12 h-10 bg-gradient-to-r from-green-400 to-green-500 rounded flex items-center justify-center text-white font-bold text-xs">
                      H
                    </div>
                    {Array(optimalIterations).fill(0).map((_, iter) => (
                      <React.Fragment key={iter}>
                        <div className="w-16 h-10 bg-gradient-to-r from-orange-400 to-red-500 rounded flex items-center justify-center text-white font-bold text-xs">
                          Oracle
                        </div>
                        <div className="w-16 h-10 bg-gradient-to-r from-blue-400 to-indigo-500 rounded flex items-center justify-center text-white font-bold text-xs">
                          Diff
                        </div>
                      </React.Fragment>
                    ))}
                    <div className="w-12 h-10 bg-gradient-to-r from-purple-400 to-pink-500 rounded flex items-center justify-center text-white font-bold text-xs">
                      M
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
          
          {circuitView === 'oracle' && (
            <div className="space-y-4">
              <p className="text-sm text-slate-700">
                The oracle marks the target state |{targetItem}⟩ by flipping its phase to -1.
                It's constructed using controlled gates based on the binary representation.
              </p>
              <div className="bg-slate-100 p-4 rounded-lg font-mono text-sm">
                <div className="text-slate-600">Target: |{targetItem}⟩ = |{targetItem.toString(2).padStart(numQubits, '0')}⟩</div>
                <div className="mt-2 text-slate-800">
                  Oracle = Multi-controlled Z-gate
                  <br />
                  (Flips phase of target state only)
                </div>
              </div>
            </div>
          )}
          
          {circuitView === 'diffuser' && (
            <div className="space-y-4">
              <p className="text-sm text-slate-700">
                The diffusion operator performs inversion about average, amplifying the target state's amplitude.
              </p>
              <div className="bg-slate-100 p-4 rounded-lg font-mono text-sm space-y-2">
                <div className="text-slate-800 font-semibold">Diffuser = H⊗ⁿ · (2|0⟩⟨0| - I) · H⊗ⁿ</div>
                <div className="text-slate-600 pl-4">
                  1. Apply H gates
                  <br />
                  2. Apply X gates
                  <br />
                  3. Multi-controlled Z
                  <br />
                  4. Apply X gates
                  <br />
                  5. Apply H gates
                </div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
      
      {/* State Visualization */}
      <div className="grid grid-cols-2 gap-6">
        <Card className="border-2 border-purple-200">
          <CardHeader className="bg-gradient-to-r from-purple-50 to-pink-50">
            <CardTitle>Quantum State Amplitudes</CardTitle>
          </CardHeader>
          <CardContent className="pt-6">
            <div className="space-y-2">
              {currentAmplitudes.map((amp, i) => (
                <div key={i} className="space-y-1">
                  <div className="flex justify-between text-sm">
                    <span className="font-mono font-semibold text-slate-700">
                      |{i}⟩ {i === targetItem && '🎯'}
                    </span>
                    <span className="text-slate-600">{amp.toFixed(3)}</span>
                  </div>
                  <div className="w-full bg-slate-200 rounded-full h-6 overflow-hidden">
                    <div
                      className={`h-full transition-all duration-500 ${
                        amp >= 0 ? 'bg-gradient-to-r from-blue-500 to-indigo-600' : 'bg-gradient-to-r from-red-500 to-pink-600'
                      }`}
                      style={{ width: `${Math.abs(amp) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
        
        <Card className="border-2 border-green-200">
          <CardHeader className="bg-gradient-to-r from-green-50 to-emerald-50">
            <CardTitle>Measurement Probabilities</CardTitle>
          </CardHeader>
          <CardContent className="pt-6">
            <div className="space-y-2">
              {probabilities.map((prob, i) => (
                <div key={i} className="space-y-1">
                  <div className="flex justify-between text-sm">
                    <span className="font-mono font-semibold text-slate-700">
                      |{i}⟩ {i === targetItem && '🎯'}
                    </span>
                    <span className="text-slate-600">{prob.toFixed(1)}%</span>
                  </div>
                  <div className="w-full bg-slate-200 rounded-full h-6 overflow-hidden">
                    <div
                      className={`h-full bg-gradient-to-r transition-all duration-500 ${
                        i === targetItem 
                          ? 'from-green-500 to-emerald-600' 
                          : 'from-slate-400 to-slate-500'
                      }`}
                      style={{ width: `${(prob / maxProb) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
      
      {/* Measurement Results */}
      {measurements.length > 0 && (
        <Card className="border-2 border-emerald-200">
          <CardHeader className="bg-gradient-to-r from-emerald-50 to-teal-50">
            <CardTitle>Measurement Results (100 shots)</CardTitle>
          </CardHeader>
          <CardContent className="pt-6">
            <div className="space-y-3">
              {measurements.map((count, i) => (
                <div key={i} className="flex items-center gap-3">
                  <div className="w-20 font-mono text-sm font-semibold text-slate-700">
                    |{i}⟩ {i === targetItem && '🎯'}
                  </div>
                  <div className="flex-1 bg-slate-200 rounded-full h-8 overflow-hidden">
                    <div
                      className={`h-full flex items-center justify-end pr-3 text-white font-bold text-sm transition-all duration-500 ${
                        i === targetItem
                          ? 'bg-gradient-to-r from-green-500 to-emerald-600'
                          : 'bg-gradient-to-r from-slate-400 to-slate-500'
                      }`}
                      style={{ width: `${count}%` }}
                    >
                      {count > 5 && `${count}`}
                    </div>
                  </div>
                  <div className="w-16 text-right text-sm text-slate-600">{count}%</div>
                </div>
              ))}
              
              <div className="mt-6 p-4 bg-gradient-to-r from-green-50 to-emerald-50 border border-green-200 rounded-lg">
                <div className="text-center">
                  <div className="text-3xl font-bold text-green-700">
                    {measurements[targetItem]}%
                  </div>
                  <div className="text-sm text-slate-600 mt-1">
                    Success Rate (Target Found)
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
      
      {/* Algorithm Info */}
      <Card className="border-2 border-slate-200">
        <CardHeader className="bg-gradient-to-r from-slate-50 to-slate-100">
          <CardTitle>How Grover's Algorithm Works</CardTitle>
        </CardHeader>
        <CardContent className="pt-6 space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <h3 className="font-semibold text-slate-800">Classical Search</h3>
              <p className="text-sm text-slate-600">
                Time Complexity: <span className="font-mono font-bold text-red-600">O(N)</span>
                <br />
                Must check items sequentially
                <br />
                For {searchSpace} items: ~{searchSpace/2} checks on average
              </p>
            </div>
            
            <div className="space-y-2">
              <h3 className="font-semibold text-slate-800">Quantum Search (Grover's)</h3>
              <p className="text-sm text-slate-600">
                Time Complexity: <span className="font-mono font-bold text-green-600">O(√N)</span>
                <br />
                Quantum parallelism + amplitude amplification
                <br />
                For {searchSpace} items: ~{optimalIterations} iterations
              </p>
            </div>
          </div>
          
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 space-y-2">
            <h3 className="font-semibold text-slate-800">Key Insight: Amplitude Amplification</h3>
            <p className="text-sm text-slate-700">
              Grover's algorithm doesn't just "find" the target—it systematically increases the probability amplitude
              of the target state while decreasing others. Each iteration rotates the quantum state closer to the target,
              achieving quadratic speedup over classical methods.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default GroverDemo;