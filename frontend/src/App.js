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

import 'reactflow/dist/style.css';
import './CustomNode.css';

const initialNodes = [];
const initialEdges = [];

function App() {
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);
  const [spaceId, setSpaceId] = useState('');
  const [error, setError] = useState(null);

  const nodeTypes = useMemo(() => ({ custom: CustomNode }), []);

  const onConnect = useCallback(
    (params) => setEdges((eds) => addEdge(params, eds)),
    [setEdges],
  );

  const getSpaceDetails = async () => {
    if (!spaceId) {
      setError('Please enter a Hugging Face Space ID');
      return;
    }
    setError(null);
    try {
      const response = await axios.get(`http://localhost:8000/api/space/?space_id=${spaceId}`);
      const { endpoints } = response.data;
      
      const priorityEndpoint = endpoints.find(e => e.category === 'priority') || endpoints[0];

      if (priorityEndpoint) {
        const newNode = {
          id: `node-${Date.now()}`,
          type: 'custom', // Use the custom node type
          data: {
            label: spaceId,
            apiName: priorityEndpoint.api_name,
            inputs: priorityEndpoint.inputs,
            outputs: priorityEndpoint.outputs,
          },
          position: { x: 250, y: 5 },
        };
        setNodes([newNode]);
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
      <div style={{ padding: '10px', borderBottom: '1px solid #eee' }}>
        <input
          type="text"
          value={spaceId}
          onChange={(e) => setSpaceId(e.target.value)}
          placeholder="Enter Hugging Face Space ID"
          style={{ marginRight: '10px', padding: '5px' }}
        />
        <button onClick={getSpaceDetails} style={{ padding: '5px' }}>
          Get Space Details
        </button>
        {error && <div style={{ color: 'red', marginTop: '10px' }}>{error}</div>}
      </div>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        nodeTypes={nodeTypes} // Register the custom node
      >
        <Controls />
        <MiniMap />
        <Background variant="dots" gap={12} size={1} />
      </ReactFlow>
    </div>
  );
}

export default App;