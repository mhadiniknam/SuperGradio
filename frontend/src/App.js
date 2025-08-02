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

import 'reactflow/dist/style.css';
import './CustomNode.css';
import './InputNode.css';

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
  }), []);

  const onConnect = useCallback(
    (params) => {
      const { source, sourceHandle, target, targetHandle } = params;
      
      const sourceNode = nodes.find(n => n.id === source);
      const targetNode = nodes.find(n => n.id === target);

      // Extract the actual component ID from the handle ID
      const sourceCompId = sourceHandle.replace('output-', '');
      const targetCompId = targetHandle.replace('input-', '');

      const sourceOutput = sourceNode.data.outputs.find(o => String(o.id) === sourceCompId);
      const targetInput = targetNode.data.inputs.find(i => String(i.id) === targetCompId);

      // Basic type checking
      if (sourceOutput && targetInput && sourceOutput.type === targetInput.type) {
        const newEdge = { ...params, animated: true, type: 'smoothstep' };
        setEdges((eds) => addEdge(newEdge, eds));

        // Update the target node's data to reflect the connection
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
        console.warn("Connection failed: Incompatible types.", {sourceOutput, targetInput});
      }
    },
    [nodes, setEdges, setNodes],
  );

  const addSpaceNode = () => {
    const newId = `node-${nodeIdCounter++}`;
    const newNode = {
      id: newId,
      type: 'inputNode',
      position: {
        x: Math.random() * 400,
        y: Math.random() * 200,
      },
      data: { onLoad: getSpaceDetails },
    };
    setNodes((nds) => nds.concat(newNode));
  };

  const getSpaceDetails = async (nodeIdToReplace, spaceId) => {
    setError(null);
    try {
      const response = await axios.get(`http://localhost:8000/api/space/?space_id=${spaceId}`);
      const { endpoints } = response.data;
      
      const priorityEndpoint = endpoints.find(e => e.category === 'priority') || endpoints[0];

      if (priorityEndpoint) {
        const loadedNode = {
          id: nodeIdToReplace,
          type: 'custom',
          data: {
            label: spaceId,
            apiName: priorityEndpoint.api_name,
            inputs: priorityEndpoint.inputs,
            outputs: priorityEndpoint.outputs,
            connections: { targets: [] }, // Initialize connection tracking
          },
        };
        
        setNodes((nds) => 
          nds.map((node) => (node.id === nodeIdToReplace ? { ...node, ...loadedNode } : node))
        );

      } else {
        setError("No usable API endpoints found for this space.");
      }

    } catch (err) {
      console.error('Error fetching space details:', err);
      if (err.response && err.response.data && err.response.data.error) {
        setError(err.response.data.error);
      } else {
        setError('Failed to fetch space details. Check the console for more information.');
      }
    }
  };

  return (
    <div style={{ height: '100vh', width: '100vw' }}>
      <div style={{ padding: '10px', borderBottom: '1px solid #eee', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <button onClick={addSpaceNode} style={{ padding: '8px 12px', fontSize: '14px' }}>
          + Add Space Node
        </button>
        {error && <div style={{ color: 'red', textAlign: 'right' }}>Error: {error}</div>}
      </div>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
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