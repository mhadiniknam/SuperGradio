import React from 'react';
import { Handle, Position } from 'reactflow';
import './OutputNode.css';

const OutputNode = ({ data, isConnectable }) => {
  const { connectedType, label, result } = data;

  const renderContent = () => {
    // If there's no result yet, show the placeholder based on connection type
    if (!result) {
      switch (connectedType) {
        case 'textbox':
          return <div className="output-content placeholder"><p>Text output will appear here.</p></div>;
        case 'image':
          return <div className="output-content placeholder"><p>Image output will appear here.</p></div>;
        case 'audio':
        case 'video':
        case 'file':
          return <div className="output-content placeholder"><p>File output will appear here.</p></div>;
        default:
          return <div className="output-content placeholder"><p>Connect an output to see the result.</p></div>;
      }
    }

    // If we have a result, render it
    switch (connectedType) {
      case 'textbox':
        return <div className="output-content text-output"><p>{result}</p></div>;
      case 'image':
        // Assuming the result is a URL to the image
        return <div className="output-content image-output"><img src={result} alt="Generated" /></div>;
      case 'audio':
      case 'video':
      case 'file':
         // Assuming the result is a URL to the file
        return (
          <div className="output-content audio-output">
            <audio controls src={result} style={{ width: '100%' }} />
          </div>
        );
      default:
        return <div className="output-content placeholder"><p>Cannot display result of type: {connectedType}</p></div>;
    }
  };

  return (
    <div className={`output-node ${data.status || ''}`}>
      <Handle
        type="target"
        position={Position.Left}
        id="target-any"
        isConnectable={isConnectable}
      />
      <div className="output-node-header">
        <strong>{label || 'Output'}</strong>
        {data.status && <span className="node-status">{data.status}</span>}
      </div>
      {renderContent()}
    </div>
  );
};

export default OutputNode;
