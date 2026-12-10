import React from 'react';
import { AlertCircle } from 'lucide-react';

/**
 * Inline error for a react-query mutation (create/update forms). Shows the
 * server's validation message instead of failing silently.
 */
const MutationError = ({ mutation, className = '' }) => {
  if (!mutation?.isError) return null;
  const message = mutation.error?.message || 'The change could not be saved. Try again.';
  return (
    <div
      role="alert"
      className={`flex items-start gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300 ${className}`}
    >
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
      <span>{message}</span>
    </div>
  );
};

export default MutationError;
