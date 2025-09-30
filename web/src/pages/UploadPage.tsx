import { useEffect, useState } from 'react'
import { api } from '@/api/client'

interface Case { id: string; name: string }

export default function UploadPage() {
const [cases, setCases] = useState<Case[]>([])
const [caseId, setCaseId] = useState('')
const [files, setFiles] = useState<FileList | null>(null)
const [result, setResult] = useState<string | null>(null)
const [error, setError] = useState<string | null>(null)
const [loading, setLoading] = useState(false)
const [uploadProgress, setUploadProgress] = useState<{current: number, total: number, batch: number} | null>(null)
const MAX_FILES = 3500 // Set your desired limit here
const BATCH_SIZE = 900 // Browser-safe batch size (under 1000)
// Removed document selection state

useEffect(() => {
	(async () => {
		const { data } = await api.get('/cases');
		setCases(data.cases || [])
	})()
}, [])

useEffect(() => {
	// Removed document fetching effect
	}, [caseId])

	async function pollStatus(caseId: string) {
		let attempts = 0;
		while (attempts < 60) { // up to 60 attempts (1 min)
			try {
				const { data } = await api.get(`/documents/status?case_id=${caseId}`);
				if (data.status === 'done') return 'done';
				if (data.status === 'error') return 'error';
			} catch (e) {
				// ignore errors, keep polling
			}
			await new Promise(res => setTimeout(res, 1000)); // wait 1s
			attempts++;
		}
		return 'timeout';
	}

async function upload() {
	setError(null)
	setResult(null)
	setLoading(true)
	setUploadProgress(null)
	if (!caseId) {
		setLoading(false)
		return setError('Select a case or enter new case name')
	}
	if (!files || files.length === 0) {
		setLoading(false)
		return setError('Select files')
	}
	if (files.length > MAX_FILES) {
		setLoading(false)
		return setError(`Too many files selected. Maximum allowed: ${MAX_FILES}`)
	}

	// Convert FileList to Array for easier manipulation
	const fileArray = Array.from(files)
	let totalUploaded = 0
	let batchIndex = 0
	const totalBatches = Math.ceil(fileArray.length / BATCH_SIZE)

	try {
		// Split files into batches to avoid browser limits
		for (let i = 0; i < fileArray.length; i += BATCH_SIZE) {
			batchIndex++
			const batch = fileArray.slice(i, i + BATCH_SIZE)
			
			// Update progress
			setUploadProgress({
				current: totalUploaded,
				total: fileArray.length,
				batch: batchIndex
			})
			
			const form = new FormData()
			form.append('case_id', caseId)
			batch.forEach(f => form.append('files', f))
			
			await api.post('/documents/upload', form)
			totalUploaded += batch.length
		}

		// Clear upload progress and show indexing status
		setUploadProgress(null)

		// Poll status until indexing is done (only after all batches)
		const status = await pollStatus(caseId)
		if (status === 'done') {
			// Fetch document count for the case
			const { data } = await api.get(`/documents/case/${caseId}`)
			setResult(data.length)
			setLoading(false)
		} else if (status === 'error') {
			setLoading(false)
			setError('Indexing failed')
		} 
	} catch (e: any) {
		setError(e?.response?.data?.detail || 'Failed')
		setLoading(false)
		setUploadProgress(null)
	}
}

   return (
	   <div className="upload-container">
		   {loading && (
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
					   {uploadProgress ? (
						   <>
							   <div style={{fontSize: '1.5em', color: '#4f8cff'}}>Uploading files...</div>
							   <div style={{marginTop: '1em', color: '#888'}}>
								   Batch {uploadProgress.batch} - Uploaded {uploadProgress.current} of {uploadProgress.total} files
							   </div>
							   <div style={{marginTop: '0.5em', width: '300px', height: '8px', background: '#eee', borderRadius: '4px', overflow: 'hidden'}}>
								   <div style={{
									   width: `${(uploadProgress.current / uploadProgress.total) * 100}%`,
									   height: '100%',
									   background: '#4f8cff',
									   transition: 'width 0.3s ease'
								   }}></div>
							   </div>
						   </>
					   ) : (
						   <>
							   <div style={{fontSize: '1.5em', color: '#4f8cff'}}>Indexing documents...</div>
							   <div style={{marginTop: '1em', color: '#888'}}>This may take a few moments depending on file size.</div>
						   </>
					   )}
				   </div>
			   </div>
		   )}
		   <div className="upload-card">
			   <h3>Upload documents</h3>
			   <div className="grid">
				   <select className="select" value={caseId} onChange={e => setCaseId(e.target.value)}>
					   <option value="">Select case</option>
					   {cases.map(c => <option value={c.id} key={c.id}>{c.name} ({c.id})</option>)}
				   </select>
				   {/* Removed select document field */}
				   <input className="input" type="file" multiple accept=".pdf,.docx,.txt,.csv,.json" onChange={e => {
					   const selectedFiles = e.target.files
					   if (selectedFiles && selectedFiles.length > MAX_FILES) {
						   setError(`Too many files selected. Maximum allowed: ${MAX_FILES}`)
						   e.target.value = '' // Clear the input
						   setFiles(null)
					   } else {
						   setError(null)
						   setFiles(selectedFiles)
					   }
				   }} />
				   {files && files.length > 0 && (
					   <div style={{color: files.length > MAX_FILES ? '#e74c3c' : '#27ae60', fontSize: '0.9em', marginTop: '0.5em'}}>
						   Selected: {files.length} / {MAX_FILES} files
					   </div>
				   )}
				   <button className="button" onClick={upload}>Upload</button>
				   {error && <div className="muted">{error}</div>}
				   
			   </div>
		   </div>
	   </div>
   )
}
