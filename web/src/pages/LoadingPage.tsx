import React from 'react';

export default function LoadingPage() {
  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      width: '100vw',
      height: '100vh',
      background: 'rgba(255,255,255,0.85)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 9999
    }}>
      <div style={{textAlign: 'center'}}>
        <div style={{fontSize: '3em', marginBottom: '0.5em'}}>⏳</div>
        <div style={{fontSize: '1.5em', color: '#4f8cff'}}>Indexing documents...</div>
        <div style={{marginTop: '1em', color: '#888'}}>This may take a few moments depending on file size.</div>
      </div>
    </div>
  );
}
