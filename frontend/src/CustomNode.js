import React from 'react';
import { Handle, Position } from 'reactflow';
import './CustomNode.css';

const renderInput = (input) => {
  const { type, label, props = {} } = input;
  const id = `input-${input.id}`;

  switch (type) {
    case 'textbox':
      return (
        <div key={id} className="custom-node-input-row">
          <label htmlFor={id}>{label}</label>
          <textarea id={id} rows={2} defaultValue={props.value || ''} />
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
      return (
        <div key={id} className="custom-node-input-row">
          <label htmlFor={id}>{label} ({props.value || props.minimum})</label>
          <input
            id={id}
            type="range"
            min={props.minimum || 0}
            max={props.maximum || 100}
            defaultValue={props.value || props.minimum}
          />
        </div>
      );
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
          <input id={id} type="file" />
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
  return (
    <div className="custom-node">
      <Handle type="target" position={Position.Top} />
      <div className="custom-node-header">
        <strong>{data.label}</strong>
        <p>/{data.apiName}</p>
      </div>
      <div className="custom-node-content">
        {data.inputs?.map(renderInput)}
      </div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
};

export default CustomNode;
