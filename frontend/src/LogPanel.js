import React, { useContext, useEffect, useRef } from 'react';
import { LogContext } from './LogContext';
import './LogPanel.css';

const LogPanel = () => {
  const { logs } = useContext(LogContext);
  const panelRef = useRef(null);

  // Auto-scroll to the bottom when new logs arrive
  useEffect(() => {
    if (panelRef.current) {
      panelRef.current.scrollTop = panelRef.current.scrollHeight;
    }
  }, [logs]);

  const getLogLevelClass = (level) => {
    switch (level) {
      case 'ERROR':
        return 'log-error';
      case 'SUCCESS':
        return 'log-success';
      case 'WARN':
        return 'log-warn';
      default:
        return 'log-info';
    }
  };

  return (
    <div className="log-panel" ref={panelRef}>
      <div className="log-header">
        <span>Application Logs</span>
      </div>
      <div className="log-content">
        {logs.map((log, index) => (
          <div key={index} className={`log-entry ${getLogLevelClass(log.level)}`}>
            <span className="log-timestamp">{new Date(log.timestamp).toLocaleTimeString()}</span>
            <span className="log-level">{log.level}</span>
            <span className="log-message">{log.message}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

export default LogPanel;
