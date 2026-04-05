import React, { useState, useEffect, useRef } from 'react';

interface LogEntry {
  timestamp: number;
  level: string;
  name: string;
  message: string;
}

export const DebugLogs: React.FC = () => {
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [isVisible, setIsVisible] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [autoScroll, setAutoScroll] = useState(true);
  const logsContainerRef = useRef<HTMLDivElement>(null);
  const eventSourceRef = useRef<EventSource | null>(null);

  const startLogStream = () => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    setIsStreaming(true);
    setLogs([]); // Clear existing logs

    const eventSource = new EventSource('http://localhost:8000/debug/logs/stream');
    eventSourceRef.current = eventSource;

    eventSource.onmessage = (event) => {
      try {
        const logEntry: LogEntry = JSON.parse(event.data);
        setLogs(prev => [...prev, logEntry]);
      } catch (error) {
        console.error('Failed to parse log entry:', error);
      }
    };

    eventSource.onerror = (error) => {
      console.error('EventSource failed:', error);
      setIsStreaming(false);
      eventSource.close();
    };
  };

  const stopLogStream = () => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
    setIsStreaming(false);
  };

  const clearLogs = () => {
    setLogs([]);
  };

  const formatTimestamp = (timestamp: number) => {
    return new Date(timestamp * 1000).toLocaleTimeString();
  };

  const getLevelColor = (level: string) => {
    switch (level) {
      case 'ERROR': return '#f44336';
      case 'WARNING': return '#ff9800';
      case 'INFO': return '#2196f3';
      case 'DEBUG': return '#9e9e9e';
      default: return '#000';
    }
  };

  // Auto-scroll to bottom when new logs arrive
  useEffect(() => {
    if (autoScroll && logsContainerRef.current) {
      logsContainerRef.current.scrollTop = logsContainerRef.current.scrollHeight;
    }
  }, [logs, autoScroll]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }
    };
  }, []);

  if (!isVisible) {
    return (
      <button
        onClick={() => setIsVisible(true)}
        style={{
          position: 'fixed',
          bottom: '20px',
          right: '20px',
          padding: '12px 20px',
          backgroundColor: '#2196f3',
          color: 'white',
          border: 'none',
          borderRadius: '25px',
          cursor: 'pointer',
          fontSize: '14px',
          fontWeight: 'bold',
          boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
          zIndex: 1000
        }}
      >
        🐛 Debug Logs
      </button>
    );
  }

  return (
    <div style={{
      position: 'fixed',
      bottom: '20px',
      right: '20px',
      width: '600px',
      height: '400px',
      backgroundColor: '#1e1e1e',
      border: '1px solid #444',
      borderRadius: '8px',
      display: 'flex',
      flexDirection: 'column',
      zIndex: 1000,
      boxShadow: '0 8px 32px rgba(0,0,0,0.3)'
    }}>
      {/* Header */}
      <div style={{
        padding: '12px 16px',
        backgroundColor: '#2d2d2d',
        borderBottom: '1px solid #444',
        borderRadius: '8px 8px 0 0',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <span style={{ color: '#fff', fontWeight: 'bold', fontSize: '14px' }}>
            🐛 Debug Logs ({logs.length})
          </span>
          {isStreaming && (
            <span style={{ 
              color: '#4caf50', 
              fontSize: '12px',
              display: 'flex',
              alignItems: 'center',
              gap: '4px'
            }}>
              <div style={{
                width: '8px',
                height: '8px',
                backgroundColor: '#4caf50',
                borderRadius: '50%',
                animation: 'pulse 1s infinite'
              }} />
              Live
            </span>
          )}
        </div>
        
        <div style={{ display: 'flex', gap: '8px' }}>
          {!isStreaming ? (
            <button
              onClick={startLogStream}
              style={{
                padding: '6px 12px',
                backgroundColor: '#4caf50',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                cursor: 'pointer',
                fontSize: '12px'
              }}
            >
              Start
            </button>
          ) : (
            <button
              onClick={stopLogStream}
              style={{
                padding: '6px 12px',
                backgroundColor: '#f44336',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                cursor: 'pointer',
                fontSize: '12px'
              }}
            >
              Stop
            </button>
          )}
          
          <button
            onClick={clearLogs}
            style={{
              padding: '6px 12px',
              backgroundColor: '#ff9800',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
              fontSize: '12px'
            }}
          >
            Clear
          </button>
          
          <button
            onClick={() => setIsVisible(false)}
            style={{
              padding: '6px 8px',
              backgroundColor: '#666',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
              fontSize: '12px'
            }}
          >
            ✕
          </button>
        </div>
      </div>

      {/* Controls */}
      <div style={{
        padding: '8px 16px',
        backgroundColor: '#252525',
        borderBottom: '1px solid #444',
        display: 'flex',
        alignItems: 'center',
        gap: '12px'
      }}>
        <label style={{
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          color: '#ccc',
          fontSize: '12px'
        }}>
          <input
            type="checkbox"
            checked={autoScroll}
            onChange={(e) => setAutoScroll(e.target.checked)}
            style={{ margin: 0 }}
          />
          Auto-scroll
        </label>
      </div>

      {/* Logs Container */}
      <div
        ref={logsContainerRef}
        style={{
          flex: 1,
          padding: '8px',
          overflow: 'auto',
          backgroundColor: '#1e1e1e',
          fontFamily: 'Monaco, "Cascadia Code", "Roboto Mono", monospace',
          fontSize: '11px',
          lineHeight: '1.4'
        }}
      >
        {logs.length === 0 ? (
          <div style={{ 
            color: '#666', 
            textAlign: 'center', 
            marginTop: '20px',
            fontStyle: 'italic'
          }}>
            {isStreaming ? 'Waiting for logs...' : 'Click "Start" to begin streaming logs'}
          </div>
        ) : (
          logs.map((log, index) => (
            <div
              key={index}
              style={{
                marginBottom: '2px',
                padding: '2px 4px',
                borderRadius: '2px',
                backgroundColor: log.level === 'ERROR' ? 'rgba(244, 67, 54, 0.1)' : 
                                log.level === 'WARNING' ? 'rgba(255, 152, 0, 0.1)' : 'transparent'
              }}
            >
              <span style={{ color: '#666' }}>
                [{formatTimestamp(log.timestamp)}]
              </span>
              <span style={{ 
                color: getLevelColor(log.level),
                fontWeight: 'bold',
                marginLeft: '8px'
              }}>
                {log.level}
              </span>
              <span style={{ color: '#888', marginLeft: '8px' }}>
                {log.name}:
              </span>
              <span style={{ color: '#fff', marginLeft: '8px' }}>
                {log.message}
              </span>
            </div>
          ))
        )}
      </div>

      <style>
        {`
          @keyframes pulse {
            0% { opacity: 1; }
            50% { opacity: 0.5; }
            100% { opacity: 1; }
          }
        `}
      </style>
    </div>
  );
};