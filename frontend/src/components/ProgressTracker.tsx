'use client'

import { useEffect, useState, useRef } from 'react'
import { getScanProgress, getScanResults } from '@/lib/api'
import { ProgressResponse, ScanResult } from '@/types'

interface ProgressTrackerProps {
  scanId: string
  onComplete: (results: ScanResult) => void
  onError: (error: string) => void
}

export default function ProgressTracker({ scanId, onComplete, onError }: ProgressTrackerProps) {
  const [progress, setProgress] = useState<ProgressResponse | null>(null)
  const intervalRef = useRef<NodeJS.Timeout | null>(null)

  useEffect(() => {
    const fetchProgress = async () => {
      try {
        const progressData = await getScanProgress(scanId) as ProgressResponse
        setProgress(progressData)

        // Check if scan is completed
        if (progressData.status === 'completed') {
          // Fetch final results
          const results = await getScanResults(scanId) as ScanResult
          onComplete(results)

          // Clear interval
          if (intervalRef.current) {
            clearInterval(intervalRef.current)
          }
        } else if (progressData.status === 'failed') {
          onError(progressData.error_message || 'Scan failed')

          // Clear interval
          if (intervalRef.current) {
            clearInterval(intervalRef.current)
          }
        }
      } catch (err: any) {
        onError(err.message || 'Failed to fetch progress')

        // Clear interval
        if (intervalRef.current) {
          clearInterval(intervalRef.current)
        }
      }
    }

    // Initial fetch
    fetchProgress()

    // Poll every 1 second
    intervalRef.current = setInterval(fetchProgress, 1000)

    // Cleanup
    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current)
      }
    }
  }, [scanId, onComplete, onError])

  if (!progress) {
    return (
      <div className="bg-cyber-dark/50 backdrop-blur-sm cyber-border p-6">
        <div className="flex items-center justify-center space-x-3">
          <svg className="animate-spin h-6 w-6 text-cyber-primary" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" 
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
          </svg>
          <span className="text-gray-400">Initializing scan...</span>
        </div>
      </div>
    )
  }

  return (
    <div className="bg-cyber-dark/50 backdrop-blur-sm cyber-border p-6">
      <div className="space-y-4">
        {/* Header */}
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold text-cyber-primary">
            Scanning Progress
          </h3>
          <span className="text-sm text-gray-400">
            {progress.status === 'running' ? 'In Progress' : progress.status}
          </span>
        </div>

        {/* Target */}
        <div className="flex items-center space-x-2 text-sm">
          <span className="text-gray-400">Target:</span>
          <span className="text-white font-mono">{progress.target}</span>
        </div>

        {/* Progress Bar */}
        <div>
          <div className="flex justify-between text-sm mb-2">
            <span className="text-gray-400">
              Tested: {progress.completed_tasks.toLocaleString()} / {progress.total_tested.toLocaleString()}
            </span>
            <span className="text-cyber-primary font-semibold">
              {progress.progress.toFixed(1)}%
            </span>
          </div>
          
          <div className="relative h-3 bg-cyber-darker rounded-full overflow-hidden">
            <div 
              className="absolute top-0 left-0 h-full bg-gradient-to-r from-cyber-primary to-cyber-secondary transition-all duration-300 ease-out"
              style={{ width: `${progress.progress}%` }}
            />
            {progress.status === 'running' && (
              <div className="absolute top-0 left-0 w-full h-full">
                <div className="scan-animation h-full" />
              </div>
            )}
          </div>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-3 gap-4">
          <div className="bg-cyber-darker/50 rounded-lg p-3">
            <div className="text-xs text-gray-400 mb-1">Live Found</div>
            <div className="text-2xl font-bold text-cyber-primary">
              {progress.live_found}
            </div>
          </div>
          
          <div className="bg-cyber-darker/50 rounded-lg p-3">
            <div className="text-xs text-gray-400 mb-1">Elapsed Time</div>
            <div className="text-2xl font-bold text-cyber-secondary">
              {progress.elapsed_time.toFixed(1)}s
            </div>
          </div>
          
          <div className="bg-cyber-darker/50 rounded-lg p-3">
            <div className="text-xs text-gray-400 mb-1">Speed</div>
            <div className="text-2xl font-bold text-white">
              {progress.elapsed_time > 0 
                ? Math.round(progress.completed_tasks / progress.elapsed_time)
                : 0}/s
            </div>
          </div>
        </div>

        {/* Status Message */}
        {progress.status === 'running' && (
          <div className="flex items-center space-x-2 text-sm text-gray-400">
            <svg className="animate-spin h-4 w-4 text-cyber-primary" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" 
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
            </svg>
            <span>Enumerating subdomains using high-speed concurrent requests...</span>
          </div>
        )}
      </div>
    </div>
  )
}
