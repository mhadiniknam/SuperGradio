import React, { useState, useCallback, useMemo } from 'react';
import axios from 'axios';
import ReactFlow, {
  MiniMap,
  Controls,
  Background,
  useNodesState,
  useEdgesState,
  addEdge,
} from 'reactflow';
import CustomNode from './CustomNode';
import InputNode from './InputNode';
import OutputNode from './OutputNode';
import RunNode from './RunNode'; // Import the new node

import 'reactflow/dist/style.css';
import './CustomNode.css';
import './InputNode.css';
import './OutputNode.css';
import './RunNode.css'; // Import the new node's styles

const initialNodes = [];
const initialEdges = [];

let nodeIdCounter = 0;

function App() {
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);
  const [error, setError] = useState(null);

  const nodeTypes = useMemo(() => ({ 
    custom: CustomNode,
    inputNode: InputNode,
    outputNode: OutputNode,
    runNode: RunNode, // Register the new node
  }), []);

  const onConnect = useCallback(
    (params) => {
      const { source, sourceHandle, target, targetHandle } = params;
      
      const sourceNode = nodes.find(n => n.id === source);
      const targetNode = nodes.find(n => n.id === target);

      // Handle trigger connections from the RunNode
      if (sourceNode.type === 'runNode') {
        const newEdge = { ...params, animated: false, type: 'step', style: { stroke: '#28a745', strokeWidth: 2 } };
        setEdges((eds) => addEdge(newEdge, eds));
        return;
      }

      // Handle connections to an OutputNode
      if (targetNode.type === 'outputNode') {
        const sourceCompId = sourceHandle.replace('output-', '');
        const sourceOutput = sourceNode.data.outputs.find(o => String(o.id) === sourceCompId);
        
        if (sourceOutput) {
          const newEdge = { ...params, animated: true, type: 'smoothstep' };
          setEdges((eds) => addEdge(newEdge, eds));
          setNodes((nds) =>
            nds.map((node) => 
              node.id === target 
                ? { ...node, data: { ...node.data, connectedType: sourceOutput.type, label: `Result: ${sourceOutput.label}` } } 
                : node
            )
          );
        }
        return; // Explicitly return after handling this case
      }

      // Handle connections between two CustomNodes
      if (sourceNode.type === 'custom' && targetNode.type === 'custom') {
        const sourceCompId = sourceHandle.replace('output-', '');
        const targetCompId = targetHandle.replace('input-', '');

        const sourceOutput = sourceNode.data.outputs.find(o => String(o.id) === sourceCompId);
        const targetInput = targetNode.data.inputs.find(i => String(i.id) === targetCompId);

        if (sourceOutput && targetInput && sourceOutput.type === targetInput.type) {
          const newEdge = { ...params, animated: true, type: 'smoothstep' };
          setEdges((eds) => addEdge(newEdge, eds));
          setNodes((nds) =>
            nds.map((node) => {
              if (node.id === target) {
                const newConnections = {
                  ...node.data.connections,
                  targets: [...(node.data.connections?.targets || []), targetCompId],
                };
                return { ...node, data: { ...node.data, connections: newConnections } };
              }
              return node;
            })
          );
        } else {
          console.warn("Connection failed: Incompatible types.", { sourceOutput, targetInput });
        }
      }
    },
    [nodes, setEdges, setNodes],
  );

  const onEdgesDelete = useCallback(
    (edgesToDelete) => {
      // ... (onEdgesDelete logic remains the same)
    },
    [setNodes]
  );

  const addNode = (type) => {
    const newId = `node-${nodeIdCounter++}`;
    let newNode;

    if (type === 'input') {
      newNode = {
        id: newId,
        type: 'inputNode',
        position: { x: Math.random() * 200, y: Math.random() * 200 },
        data: { onLoad: getSpaceDetails },
      };
    } else if (type === 'output') {
      newNode = {
        id: newId,
        type: 'outputNode',
        position: { x: Math.random() * 200 + 500, y: Math.random() * 200 },
        data: { label: 'Output' },
      };
    } else { // 'run'
      newNode = {
        id: newId,
        type: 'runNode',
        position: { x: 50, y: Math.random() * 200 },
        data: { onRun: handleRun },
      };
    }
    setNodes((nds) => nds.concat(newNode));
  };

  const getSpaceDetails = async (nodeIdToReplace, spaceId) => {
    setError(null);
    console.log(`[getSpaceDetails] Starting fetch for spaceId: ${spaceId}`);
    setNodes(nds => nds.map(n => n.id === nodeIdToReplace ? { ...n, data: { ...n.data, error: null } } : n));

    try {
      const response = await axios.get(`http://localhost:8000/api/space/?space_id=${spaceId}`);
      console.log('[getSpaceDetails] Received response from backend:', response);

      const { endpoints } = response.data;
      console.log('[getSpaceDetails] Extracted endpoints:', endpoints);
      
      const priorityEndpoint = endpoints.find(e => e.category === 'priority') || endpoints[0];
      console.log('[getSpaceDetails] Selected priority endpoint:', priorityEndpoint);

      if (priorityEndpoint) {
        const originalNode = nodes.find(n => n.id === nodeIdToReplace);

        const loadedNode = {
          id: nodeIdToReplace,
          type: 'custom',
          position: originalNode?.position || { x: 100, y: 100 }, // Preserve position
          data: {
            label: spaceId,
            apiName: priorityEndpoint.api_name,
            inputs: priorityEndpoint.inputs,
            outputs: priorityEndpoint.outputs,
            connections: { targets: [] },
          },
        };
        
        console.log('[getSpaceDetails] Replacing input node with new custom node:', loadedNode);
        setNodes((nds) => 
          nds.map((node) => (node.id === nodeIdToReplace ? loadedNode : node))
        );
        console.log('[getSpaceDetails] Node replacement complete.');

      } else {
        console.error("[getSpaceDetails] No usable API endpoints found.");
        throw new Error("No usable API endpoints found for this space.");
      }

    } catch (err) {
      const errorMessage = err.response?.data?.error || err.message || 'Failed to fetch space details.';
      console.error('[getSpaceDetails] Error caught:', err);
      setError(errorMessage);
      setNodes(nds => nds.map(n => n.id === nodeIdToReplace ? { ...n, data: { ...n.data, error: errorMessage, onLoad: getSpaceDetails } } : n));
    }
  };

  const resetNodeStatuses = () => {
    setNodes(nds => 
      nds.map(n => {
        const { status, result, ...restData } = n.data;
        return { ...n, data: restData };
      })
    );
  };

  const pollForResult = async (nodeId, jobId, executionResults, nodesMap) => {
    const poll = async () => {
      try {
        const response = await axios.get(`http://localhost:8000/api/result/${jobId}`);
        
        if (response.data.status === 'processing') {
          setTimeout(poll, 2000); // Poll every 2 seconds
        } else if (response.data.status === 'completed') {
          executionResults.set(nodeId, response.data.result);
          setNodes(nds => nds.map(n => n.id === nodeId ? { ...n, data: { ...n.data, status: 'success', result: response.data.result } } : n));
          
          // Trigger next nodes
          await processNextNodes(nodeId, executionResults, nodesMap);
        } else if (response.data.status === 'error') {
          throw new Error(response.data.error);
        }
      } catch (e) {
        setError(`Error polling for node ${nodeId}: ${e.message}`);
        setNodes(nds => nds.map(n => n.id === nodeId ? { ...n, data: { ...n.data, status: 'error', error: e.message } } : n));
      }
    };
    poll();
  };

  const processNextNodes = async (currentNodeId, executionResults, nodesMap) => {
    const adj = new Map(nodes.map(n => [n.id, []]));
    for (const edge of edges) {
      adj.get(edge.source).push(edge.target);
    }

    const nextNodeIds = adj.get(currentNodeId) || [];
    for (const nextNodeId of nextNodeIds) {
      const nextNode = nodesMap.get(nextNodeId);
      await executeNode(nextNode, executionResults, nodesMap);
    }
  };

  const executeNode = async (node, executionResults, nodesMap) => {
    if (!node || executionResults.has(node.id)) return;

    setNodes(nds => nds.map(n => n.id === node.id ? { ...n, data: { ...n.data, status: 'running' } } : n));

    try {
      if (node.type === 'custom') {
        const apiInputs = node.data.inputs.map(input => {
          const incomingEdge = edges.find(e => e.target === node.id && e.targetHandle === `input-${input.id}`);
          if (incomingEdge) {
            const sourceNode = nodesMap.get(incomingEdge.source);
            const sourceResult = executionResults.get(incomingEdge.source);
            const outputIndex = sourceNode.data.outputs.findIndex(o => `output-${o.id}` === incomingEdge.sourceHandle);
            return Array.isArray(sourceResult) ? sourceResult[outputIndex] : sourceResult;
          } else {
            const controlId = `node-${node.id}-input-${input.id}`;
            const element = document.getElementById(controlId);
            if (!element) return null;
            return element.type === 'checkbox' ? element.checked : element.value;
          }
        }).filter(input => input !== null);

        const response = await axios.post('http://localhost:8000/api/predict/', {
          space_id: node.data.label,
          api_name: node.data.apiName,
          inputs: apiInputs,
        });

        if (response.data.error) throw new Error(response.data.error);

        if (response.data.job_id) {
          setNodes(nds => nds.map(n => n.id === node.id ? { ...n, data: { ...n.data, status: 'polling' } } : n));
          await pollForResult(node.id, response.data.job_id, executionResults, nodesMap);
        } else {
          executionResults.set(node.id, response.data.result);
          setNodes(nds => nds.map(n => n.id === node.id ? { ...n, data: { ...n.data, status: 'success', result: response.data.result } } : n));
          await processNextNodes(node.id, executionResults, nodesMap);
        }

      } else if (node.type === 'outputNode') {
         const incomingEdge = edges.find(e => e.target === node.id);
         if (incomingEdge) {
           const finalResult = executionResults.get(incomingEdge.source);
           const sourceNode = nodesMap.get(incomingEdge.source);
           const outputIndex = sourceNode.data.outputs.findIndex(o => `output-${o.id}` === incomingEdge.sourceHandle);
           const displayResult = Array.isArray(finalResult) ? finalResult[outputIndex] : finalResult;
           setNodes(nds => nds.map(n => n.id === node.id ? { ...n, data: { ...n.data, status: 'success', result: displayResult } } : n));
         }
         await processNextNodes(node.id, executionResults, nodesMap);
      }
    } catch (e) {
      setError(`Error at node ${node.data.label || node.id}: ${e.message}`);
      setNodes(nds => nds.map(n => n.id === node.id ? { ...n, data: { ...n.data, status: 'error', error: e.message } } : n));
    }
  };

  const handleRun = async () => {
    resetNodeStatuses();
    setError(null);

    const nodesMap = new Map(nodes.map(n => [n.id, n]));
    const inDegree = new Map(nodes.map(n => [n.id, 0]));

    for (const edge of edges) {
      inDegree.set(edge.target, (inDegree.get(edge.target) || 0) + 1);
    }

    const executionResults = new Map();
    const initialNodes = nodes.filter(n => inDegree.get(n.id) === 0);

    for (const node of initialNodes) {
      await executeNode(node, executionResults, nodesMap);
    }
  };

  return (
    <div style={{ height: '100vh', width: '100vw' }}>
      <div style={{ padding: '10px', borderBottom: '1px solid #eee', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <button onClick={() => addNode('run')} style={{ padding: '8px 12px', fontSize: '14px', marginRight: '10px' }}>
            + Add Run Node
          </button>
          <button onClick={() => addNode('input')} style={{ padding: '8px 12px', fontSize: '14px', marginRight: '10px' }}>
            + Add Space Node
          </button>
          <button onClick={() => addNode('output')} style={{ padding: '8px 12px', fontSize: '14px' }}>
            + Add Output Node
          </button>
        </div>
        {error && <div style={{ color: 'red', textAlign: 'right' }}>Error: {error}</div>}
      </div>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onEdgesDelete={onEdgesDelete}
        nodeTypes={nodeTypes}
      >
        <Controls />
        <MiniMap />
        <Background variant="dots" gap={12} size={1} />
      </ReactFlow>
    </div>
  );
}

export default App;