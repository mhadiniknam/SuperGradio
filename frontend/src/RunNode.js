import React from 'react';
import { Handle, Position } from 'reactflow';
import './RunNode.css';

const RunNode = ({ data, isConnectable }) => {
  const handleRun = () => {
    // The onRun callback is now called without any arguments
    data.onRun();
  };

  return (
    <div className="run-node">
      <div className="run-node-header">
        <strong>Run Workflow</strong>
      </div>
      <div className="run-node-content">
        <p>Connect this node to the start of your flow and click the button to begin.</p>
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
