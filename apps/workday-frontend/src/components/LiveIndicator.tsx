interface LiveIndicatorProps {
  isLive: boolean
  lastUpdated?: Date
}

export function LiveIndicator({ isLive, lastUpdated }: LiveIndicatorProps) {
  return (
    <div className="flex items-center gap-2 text-sm text-gray-500">
      <span
        className={`w-2 h-2 rounded-full flex-shrink-0 ${
          isLive ? 'bg-green-500 animate-pulse' : 'bg-gray-400'
        }`}
      />
      <span className="font-medium">{isLive ? 'Live (3s)' : 'Offline'}</span>
      {lastUpdated && (
        <span className="text-xs text-gray-400">
          · {lastUpdated.toLocaleTimeString()}
        </span>
      )}
    </div>
  )
}
