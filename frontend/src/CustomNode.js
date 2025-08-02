import React, { useState } from 'react';
import { Handle, Position } from 'reactflow';
import './CustomNode.css';

// A dedicated component for the slider to manage its own state
const SliderInput = ({ id, label, props }) => {
  const [value, setValue] = useState(props.value || props.minimum);

  return (
    <div className="custom-node-input-row">
      <label htmlFor={id}>{label} ({value})</label>
      <input
        id={id}
        type="range"
        min={props.minimum || 0}
        max={props.maximum || 100}
        value={value}
        onChange={(e) => setValue(e.target.value)}
      />
    </div>
  );
};

const renderInput = (input) => {
  const { type, label, props = {} } = input;
  const id = `input-${input.id}`;

  switch (type) {
    case 'textbox':
      return (
        <div key={id} className="custom-node-input-row">
          <label htmlFor={id}>{label}</label>
          <textarea id={id} rows={3} defaultValue={props.value || ''} />
        </div>
      );
    case 'number':
      return (
        <div key={id} className="custom-node-input-row">
          <label htmlFor={id}>{label}</label>
          <input id={id} type="number" defaultValue={props.value || 0} />
        </div>
      );
    case 'slider':
      // Use the new stateful component for sliders
      return <SliderInput key={id} id={id} label={label} props={props} />;
    case 'checkbox':
      return (
        <div key={id} className="custom-node-input-row checkbox">
          <input id={id} type="checkbox" defaultChecked={props.value || false} />
          <label htmlFor={id}>{label}</label>
        </div>
      );
    case 'dropdown':
      return (
        <div key={id} className="custom-node-input-row">
          <label htmlFor={id}>{label}</label>
          <select id={id} defaultValue={props.value}>
            {props.choices?.map((choice, index) => (
              <option key={index} value={choice}>
                {choice}
              </option>
            ))}
          </select>
        </div>
      );
    case 'image':
    case 'audio':
    case 'video':
    case 'file':
      return (
        <div key={id} className="custom-node-input-row">
          <label htmlFor={id}>{label} ({type})</label>
          <div className="file-input-wrapper">
            <input id={id} type="file" />
            <button>Upload</button>
          </div>
        </div>
      );
    default:
      return (
        <div key={id} className="custom-node-input-row">
          <label>{label} ({type})</label>
          <span>Unsupported type</span>
        </div>
      );
  }
};

const CustomNode = ({ data }) => {
  const [isAdvancedVisible, setAdvancedVisible] = useState(false);

  const primaryTypes = ['textbox', 'image', 'audio', 'video', 'file'];
  const primaryInputs = data.inputs?.filter(input => primaryTypes.includes(input.type));
  const advancedInputs = data.inputs?.filter(input => !primaryTypes.includes(input.type));

  return (
    <div className="custom-node">
      <Handle type="target" position={Position.Top} />
      <div className="custom-node-header">
        <strong>{data.label}</strong>
        <p>/{data.apiName}</p>
      </div>
      <div className="custom-node-content">
        {primaryInputs?.map(renderInput)}
        
        {advancedInputs && advancedInputs.length > 0 && (
          <div className="advanced-settings">
            <button 
              className="advanced-settings-toggle" 
              onClick={() => setAdvancedVisible(!isAdvancedVisible)}
            >
              {isAdvancedVisible ? '▼' : '►'} Advanced Settings
            </button>
            {isAdvancedVisible && (
              <div className="advanced-settings-content">
                {advancedInputs.map(renderInput)}
              </div>
            )}
          </div>
        )}
      </div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
};

export default CustomNode;
