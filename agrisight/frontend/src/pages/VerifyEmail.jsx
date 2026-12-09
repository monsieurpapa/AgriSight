import React, { useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { CheckCircle, Loader2, XCircle } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { authAPI } from '../lib/authAPI';

/**
 * Landing page for the link in the sign-up verification e-mail
 * (/verify-email/:key). Confirms the address through
 * POST /api/auth/registration/verify-email/.
 */
const VerifyEmail = () => {
  const { key } = useParams();
  const [state, setState] = useState('verifying'); // verifying | done | failed
  const [message, setMessage] = useState('');
  const sent = useRef(false);

  useEffect(() => {
    if (sent.current) return; // StrictMode runs effects twice in dev
    sent.current = true;
    authAPI
      .verifyEmail(key)
      .then(() => setState('done'))
      .catch((error) => {
        setState('failed');
        setMessage(
          error?.status === 404
            ? 'This verification link is invalid or has expired.'
            : error?.message || 'We could not verify your e-mail address.'
        );
      });
  }, [key]);

  return (
    <div className="min-h-screen bg-gradient-to-br from-green-50 to-blue-50 dark:from-gray-900 dark:to-gray-800 flex items-center justify-center p-4">
      <Card className="w-full max-w-md text-center">
        <CardHeader>
          <div className="flex justify-center mb-4">
            {state === 'verifying' && <Loader2 className="h-10 w-10 animate-spin text-green-600" />}
            {state === 'done' && <CheckCircle className="h-10 w-10 text-green-600" />}
            {state === 'failed' && <XCircle className="h-10 w-10 text-red-600" />}
          </div>
          <CardTitle className="text-2xl">
            {state === 'verifying' && 'Verifying your e-mail…'}
            {state === 'done' && 'E-mail verified'}
            {state === 'failed' && 'Verification failed'}
          </CardTitle>
          <CardDescription>
            {state === 'done' && 'Your account is active. You can now sign in.'}
            {state === 'failed' && message}
          </CardDescription>
        </CardHeader>
        {state !== 'verifying' && (
          <CardContent className="space-y-2">
            <Link to="/login" className="inline-block font-medium text-green-600 hover:underline">
              Go to sign in
            </Link>
            {state === 'failed' && (
              <p className="text-sm text-gray-600 dark:text-gray-400">
                Need a new link? <Link to="/register" className="text-green-600 hover:underline">Register again</Link> or contact support.
              </p>
            )}
          </CardContent>
        )}
      </Card>
    </div>
  );
};

export default VerifyEmail;
