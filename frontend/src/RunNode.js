import React, { useContext } from 'react';
import { Handle, Position } from 'reactflow';
import { WorkflowContext } from './App'; // Import context from App.js
import './RunNode.css';

const RunNode = ({ data, isConnectable }) => {
  const { handleRun } = useContext(WorkflowContext); // Consume the context

  return (
    <div className="run-node">
      <div className="run-node-header">
        <strong>Run Workflow</strong>
      </div>
      <div className="run-node-content">
        <p>Connect this node to the start of your flow and click the button to begin.</p>
        {/* The button now calls the function directly from the context */}
        <button onClick={handleRun} className="run-button">
          &#9658; Run Flow
        </button>
      </div>
      <Handle
        type="source"
        position={Position.Right}
        id="source-trigger"
        isConnectable={isConnectable}
      />
    </div>
  );
};

export default RunNode;
