import { useState, useEffect } from 'react'
import './App.css'

interface Job {
  id: number;
  title: string;
  company: string;
  location: string;
  status: string;
  applicationType: string;
  relevanceScore: number;
  sourceUrl: string;
  createdAt: string;
  estimatedSalary?: string;
}

interface PendingQuestion {
  id: number;
  question: string;
}

const JobTable = ({ jobs, title, onGenerate, onAutoApply, loading }: { jobs: Job[], title: string, onGenerate: (id: number) => void, onAutoApply: (id: number) => void, loading: boolean }) => {
  const [currentPage, setCurrentPage] = useState(1);
  const [sortConfig, setSortConfig] = useState<{ key: keyof Job | 'salaryValue', direction: 'asc' | 'desc' } | null>({ key: 'relevanceScore', direction: 'desc' });
  const [filterText, setFilterText] = useState("");
  const pageSize = 10;
  
  const handleSort = (key: keyof Job | 'salaryValue') => {
    let direction: 'asc' | 'desc' = 'asc';
    if (sortConfig && sortConfig.key === key && sortConfig.direction === 'asc') {
      direction = 'desc';
    }
    setSortConfig({ key, direction });
  };

  const getSalaryValue = (job: Job) => {
    if (!job.estimatedSalary || job.estimatedSalary === 'N/A' || job.estimatedSalary === 'Processing...') return 0;
    const match = job.estimatedSalary.match(/\d+(\.\d+)?/);
    return match ? parseFloat(match[0]) : 0;
  };

  const filteredJobs = jobs.filter(job => 
    Object.values(job).some(val => 
      val && val.toString().toLowerCase().includes(filterText.toLowerCase())
    )
  );

  const sortedJobs = [...filteredJobs].sort((a, b) => {
    if (!sortConfig) return 0;
    const { key, direction } = sortConfig;
    
    let aValue: any = key === 'salaryValue' ? getSalaryValue(a) : a[key as keyof Job];
    let bValue: any = key === 'salaryValue' ? getSalaryValue(b) : b[key as keyof Job];
    
    if (aValue === null || aValue === undefined) aValue = '';
    if (bValue === null || bValue === undefined) bValue = '';

    if (aValue < bValue) return direction === 'asc' ? -1 : 1;
    if (aValue > bValue) return direction === 'asc' ? 1 : -1;
    return 0;
  });

  const totalPages = Math.ceil(sortedJobs.length / pageSize) || 1;
  // Ensure current page is valid when filtering changes
  useEffect(() => {
    if (currentPage > totalPages) setCurrentPage(1);
  }, [totalPages, currentPage]);

  const currentJobs = sortedJobs.slice((currentPage - 1) * pageSize, currentPage * pageSize);

  const renderSortIndicator = (key: keyof Job | 'salaryValue') => {
    if (sortConfig?.key === key) {
      return sortConfig.direction === 'asc' ? ' ↑' : ' ↓';
    }
    return '';
  };

  return (
    <section className="job-list">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
        <h2 style={{ margin: 0 }}>{title} ({filteredJobs.length})</h2>
        <input 
          type="text" 
          placeholder="Filter table..." 
          value={filterText}
          onChange={(e) => setFilterText(e.target.value)}
          style={{ padding: '0.4rem', borderRadius: '4px', border: '1px solid #555', background: '#333', color: '#fff' }}
        />
      </div>
      {loading ? (
        <p>Loading jobs...</p>
      ) : (
        <>
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th onClick={() => handleSort('title')} style={{ cursor: 'pointer' }}>Job Detail{renderSortIndicator('title')}</th>
                  <th onClick={() => handleSort('applicationType')} style={{ cursor: 'pointer' }}>Type{renderSortIndicator('applicationType')}</th>
                  <th onClick={() => handleSort('salaryValue')} style={{ cursor: 'pointer' }}>Salary{renderSortIndicator('salaryValue')}</th>
                  <th onClick={() => handleSort('relevanceScore')} style={{ cursor: 'pointer' }}>Score{renderSortIndicator('relevanceScore')}</th>
                  <th onClick={() => handleSort('status')} style={{ cursor: 'pointer' }}>Status{renderSortIndicator('status')}</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {currentJobs.map(job => (
                  <tr key={job.id}>
                    <td>
                      <div className="job-info">
                        <a href={job.sourceUrl} target="_blank" rel="noopener noreferrer" className="job-link">
                          <span className="job-title">{job.title} 🔗</span>
                        </a>
                        <span className="job-company">{job.company}</span>
                      </div>
                    </td>
                    <td><span className="badge">{job.applicationType}</span></td>
                    <td style={{ color: '#00ffaa', fontWeight: '500' }}>{job.estimatedSalary || 'Processing...'}</td>
                    <td>
                      <div className="score-meter">
                        <div className="score-fill" style={{width: `${(job.relevanceScore || 0) * 100}%`}}></div>
                        <span>{Math.round((job.relevanceScore || 0) * 100)}%</span>
                      </div>
                    </td>
                    <td><span className={`status ${job.status.toLowerCase().replace('_', '-')}`}>{job.status}</span></td>
                    <td>
                      <button 
                        className="btn-generate" 
                        onClick={() => onAutoApply(job.id)}
                        disabled={job.status === 'APPLIED' || job.status === 'APPLYING'}
                        style={{backgroundColor: '#10b981', color: '#fff'}}
                      >
                        Auto Apply
                      </button>
                    </td>
                  </tr>
                ))}
                {currentJobs.length === 0 && (
                  <tr>
                    <td colSpan={6} style={{textAlign: 'center', padding: '2rem'}}>No jobs match your filter.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
          {totalPages > 1 && (
            <div className="pagination" style={{ display: 'flex', gap: '10px', justifyContent: 'center', marginTop: '1rem', alignItems: 'center' }}>
              <button 
                onClick={() => setCurrentPage(p => Math.max(1, p - 1))} 
                disabled={currentPage === 1}
                style={{ padding: '6px 12px', borderRadius: '4px', border: '1px solid #ccc', cursor: currentPage === 1 ? 'not-allowed' : 'pointer' }}
              >
                Previous
              </button>
              <span>Page {currentPage} of {totalPages}</span>
              <button 
                onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))} 
                disabled={currentPage === totalPages}
                style={{ padding: '6px 12px', borderRadius: '4px', border: '1px solid #ccc', cursor: currentPage === totalPages ? 'not-allowed' : 'pointer' }}
              >
                Next
              </button>
            </div>
          )}
        </>
      )}
    </section>
  );
};

function App() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);
  const [pendingQuestions, setPendingQuestions] = useState<PendingQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [searchKeyword, setSearchKeyword] = useState("");

  const fetchJobs = () => {
    setLoading(true);
    fetch('http://localhost:8080/api/jobs')
      .then(res => res.json())
      .then(data => {
        setJobs(data);
        setLoading(false);
      })
      .catch(err => {
        console.error("Failed to fetch jobs:", err);
        setLoading(false);
      });
  };

  const handleResumeUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    fetch('http://localhost:8080/api/profile/resume', {
      method: 'POST',
      body: formData,
    })
    .then(res => res.json())
    .then(data => {
      if (data.status === "success") {
        alert("Resume uploaded successfully!");
      } else {
        alert("Error uploading resume: " + data.error);
      }
    })
    .catch(err => alert("Error uploading resume: " + err));
    
    // reset input
    event.target.value = '';
  };

  const fetchQuestions = () => {
    fetch('http://localhost:8080/api/profile/questions')
      .then(res => res.json())
      .then(data => setPendingQuestions(data))
      .catch(err => console.error("Failed to fetch questions:", err));
  };

  useEffect(() => {
    fetchJobs();
    fetchQuestions();
    
    // Poll for questions occasionally
    const interval = setInterval(fetchQuestions, 10000);
    return () => clearInterval(interval);
  }, []);

  const handleScrape = () => {
    setLoading(true);
    let url = 'http://localhost:8080/api/jobs/fetch';
    if (searchKeyword.trim()) {
      url += `?keywords=${encodeURIComponent(searchKeyword.trim())}`;
    }
    fetch(url, { method: 'POST' })
      .then(() => fetchJobs());
  };

  const handleGenerate = (jobId: number) => {
    alert("Generating application... This may take a minute.");
    fetch(`http://localhost:8080/api/jobs/${jobId}/generate`, { method: 'POST' })
      .then(res => res.text())
      .then(msg => {
        alert(msg);
        fetchJobs();
      })
      .catch(err => alert("Error: " + err));
  };

  const handleAutoApply = (jobId: number) => {
    alert("Auto-applying to job... Please watch your backend terminal logs.");
    fetch(`http://localhost:8080/api/jobs/${jobId}/apply`, { method: 'POST' })
      .then(res => res.json())
      .then(job => {
        alert("Apply finished with status: " + job.status);
        fetchJobs();
      })
      .catch(err => alert("Error: " + err));
  };

  const submitAnswer = (questionText: string, idx: number) => {
    const answerText = answers[idx];
    if (!answerText) return;
    
    fetch('http://localhost:8080/api/profile/questions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: questionText, answer: answerText })
    })
    .then(res => res.json())
    .then(() => {
      alert("Answer saved to profile!");
      fetchQuestions();
      setAnswers(prev => {
        const next = {...prev};
        delete next[idx];
        return next;
      });
    })
    .catch(err => alert("Error saving answer: " + err));
  };

  const isRecent = (dateStr: string) => {
    const date = new Date(dateStr);
    const now = new Date();
    return (now.getTime() - date.getTime()) < 24 * 60 * 60 * 1000;
  };

  const sortedJobs = [...jobs].sort((a, b) => (b.relevanceScore || 0) - (a.relevanceScore || 0));
  const verificationQueue = sortedJobs.filter(j => j.status === 'INTERVENTION_REQUIRED' || j.status === 'MISSING_INFO');
  const recentApplied = sortedJobs.filter(j => j.status === 'APPLIED' && isRecent(j.createdAt));
  const appliedJobs = sortedJobs.filter(j => j.status === 'APPLIED');
  const pendingJobs = sortedJobs.filter(j => j.status !== 'APPLIED');

  return (
    <div className="container">
      <header>
        <h1>JobPortal Dashboard</h1>
        <p>Automated Job Sourcing & Application Pipeline</p>
        <div className="actions" style={{ display: 'flex', gap: '10px', justifyContent: 'center', alignItems: 'center' }}>
          <input 
            type="text" 
            placeholder="Custom Search Keyword (Optional)" 
            value={searchKeyword}
            onChange={(e) => setSearchKeyword(e.target.value)}
            style={{ padding: '0.5rem', borderRadius: '4px', border: '1px solid #555', background: '#333', color: '#fff', width: '250px' }}
          />
          <button onClick={handleScrape} className="btn-scrape" disabled={loading}>
            {loading ? 'Processing...' : 'Scrape New Jobs'}
          </button>
          
          <a href="http://localhost:8080/api/profile/resume" className="btn-scrape" style={{ background: '#33b5e5', textDecoration: 'none', display: 'inline-block' }} download="resume.pdf">
            Download Resume
          </a>
          
          <label className="btn-scrape" style={{ background: '#ffbb33', color: '#000', cursor: 'pointer' }}>
            Upload Resume
            <input type="file" accept=".pdf" style={{ display: 'none' }} onChange={handleResumeUpload} />
          </label>
        </div>
      </header>

      <main>
        <div className="main-layout" style={{ display: 'flex', gap: '2rem', height: '100%', minHeight: 0 }}>
          
          {/* LEFT COLUMN: Stats & Tables */}
          <div className="left-column" style={{ flex: '3', display: 'flex', flexDirection: 'column', minWidth: 0, minHeight: 0 }}>
            <section className="stats">
              <div className="stat-card">
                <h3>Total Sourced</h3>
                <p>{jobs.length}</p>
              </div>
              <div className="stat-card urgent">
                <h3>Needs Verification</h3>
                <p>{verificationQueue.length}</p>
              </div>
              <div className="stat-card success">
                <h3>Applied (24h)</h3>
                <p>{recentApplied.length}</p>
              </div>
            </section>

            <div className="tables-container">
              <JobTable 
                jobs={pendingJobs} 
                title="Pending / To Be Applied" 
                loading={loading} 
                onGenerate={handleGenerate} 
                onAutoApply={handleAutoApply} 
              />
              
              <JobTable 
                jobs={appliedJobs} 
                title="Successfully Applied" 
                loading={loading} 
                onGenerate={handleGenerate} 
                onAutoApply={handleAutoApply} 
              />
            </div>
          </div>

          {/* RIGHT COLUMN: Sidebar Alerts */}
          {(pendingQuestions.length > 0 || verificationQueue.length > 0) && (
            <div className="right-column" style={{ flex: '1', display: 'flex', flexDirection: 'column', gap: '2rem', minWidth: '320px', overflowY: 'auto', paddingRight: '0.5rem' }}>
              
              {pendingQuestions.length > 0 && (
                <section className="alert-section" style={{ backgroundColor: '#2a2400', borderColor: '#ffd700', margin: 0 }}>
                  <h2 style={{ color: '#ffd700', marginTop: 0, fontSize: '1.2rem' }}>🧠 Profile Learning</h2>
                  <p style={{ color: '#ddd', fontSize: '0.9rem' }}>The AI got stuck on these questions. Answer them once to save them permanently!</p>
                  <div className="questions-list">
                    {pendingQuestions.map((pq, i) => (
                      <div key={i} className="question-item" style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginTop: '15px', background: 'rgba(0,0,0,0.2)', padding: '10px', borderRadius: '6px' }}>
                        <strong style={{ color: '#fff', fontSize: '0.95rem' }}>{pq.question}</strong>
                        <input 
                          type="text" 
                          placeholder="Your answer..."
                          value={answers[pq.id] || ''}
                          onChange={(e) => setAnswers({...answers, [pq.id]: e.target.value})}
                          style={{ padding: '8px', borderRadius: '4px', border: '1px solid #555', background: '#222', color: '#fff' }}
                        />
                        <button 
                          onClick={() => submitAnswer(pq.question, pq.id)}
                          style={{ backgroundColor: '#ffd700', color: '#000', padding: '8px 16px', border: 'none', borderRadius: '4px', fontWeight: 'bold', cursor: 'pointer' }}
                        >
                          Save Answer
                        </button>
                      </div>
                    ))}
                  </div>
                </section>
              )}

              {verificationQueue.length > 0 && (
                <section className="alert-section" style={{ borderColor: '#ff4444', margin: 0 }}>
                  <h2 style={{ marginTop: 0, fontSize: '1.2rem', color: '#ff4444' }}>⚠️ Action Required</h2>
                  <p style={{ color: '#aaa', fontSize: '0.9rem' }}>These jobs need manual verification (e.g. OTP, Captcha).</p>
                  <div className="verification-grid" style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginTop: '1rem' }}>
                    {verificationQueue.map(job => (
                      <div key={job.id} className="verification-card" style={{ background: 'rgba(255, 68, 68, 0.1)', borderColor: 'rgba(255, 68, 68, 0.3)' }}>
                        <h4 style={{ color: '#fff', marginBottom: '4px' }}>{job.title}</h4>
                        <p style={{ color: '#ccc', margin: 0 }}>{job.company}</p>
                        <button className="btn-action" onClick={() => handleAutoApply(job.id)} style={{ width: '100%', marginTop: '10px' }}>Resolve Manually</button>
                      </div>
                    ))}
                  </div>
                </section>
              )}

            </div>
          )}

        </div>
      </main>
    </div>
  )
}

export default App
