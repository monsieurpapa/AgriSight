import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { 
  AlertTriangle, 
  Home, 
  ArrowLeft, 
  RefreshCw, 
  Wifi, 
  WifiOff,
  Server,
  Shield,
  FileX,
  Clock
} from 'lucide-react';
import { Button } from '../ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../ui/card';
import { useAuth } from '../../contexts/AuthContext';

const ErrorPage = ({ 
  status = 500, 
  title, 
  description, 
  showRetry = true,
  showBack = true 
}) => {
  const navigate = useNavigate();
  const location = useLocation();
  const { isAuthenticated, getDefaultPath } = useAuth();

  const getErrorConfig = (status) => {
    switch (status) {
      case 400:
        return {
          icon: <AlertTriangle className="h-16 w-16 text-yellow-600" />,
          title: "Bad request",
          description: "The request was invalid or cannot be processed.",
          bgColor: "bg-yellow-50 dark:bg-yellow-900/10",
          borderColor: "border-yellow-200 dark:border-yellow-800"
        };
      case 401:
        return {
          icon: <Shield className="h-16 w-16 text-blue-600" />,
          title: "Log in required",
          description: "Please log in to access this page.",
          bgColor: "bg-blue-50 dark:bg-blue-900/10",
          borderColor: "border-blue-200 dark:border-blue-800"
        };
      case 403:
        return {
          icon: <Shield className="h-16 w-16 text-red-600" />,
          title: "No access",
          description: "You don't have permission to access this resource.",
          bgColor: "bg-red-50 dark:bg-red-900/10",
          borderColor: "border-red-200 dark:border-red-800"
        };
      case 404:
        return {
          icon: <FileX className="h-16 w-16 text-gray-600" />,
          title: "Page not found",
          description: "The page you're looking for doesn't exist or has been moved.",
          bgColor: "bg-gray-50 dark:bg-gray-900/10",
          borderColor: "border-gray-200 dark:border-gray-800"
        };
      case 500:
        return {
          icon: <Server className="h-16 w-16 text-red-600" />,
          title: "Server error",
          description: "The server hit an error while handling this request. Reload the page; if it keeps happening, contact support.",
          bgColor: "bg-red-50 dark:bg-red-900/10",
          borderColor: "border-red-200 dark:border-red-800"
        };
      case 502:
        return {
          icon: <Server className="h-16 w-16 text-orange-600" />,
          title: "Server unreachable",
          description: "The server did not respond. It is usually back within a minute: reload the page.",
          bgColor: "bg-orange-50 dark:bg-orange-900/10",
          borderColor: "border-orange-200 dark:border-orange-800"
        };
      case 503:
        return {
          icon: <Server className="h-16 w-16 text-yellow-600" />,
          title: "Down for maintenance",
          description: "AgriSight is being updated. Reload the page in a few minutes.",
          bgColor: "bg-yellow-50 dark:bg-yellow-900/10",
          borderColor: "border-yellow-200 dark:border-yellow-800"
        };
      case 504:
        return {
          icon: <Clock className="h-16 w-16 text-warn" />,
          title: "Request timed out",
          description: "The server took too long to answer. Reload the page to try again.",
          bgColor: "bg-warn-dim/20",
          borderColor: "border-warn/40"
        };
      case 'NETWORK_ERROR':
        return {
          icon: <WifiOff className="h-16 w-16 text-red-600" />,
          title: "No connection",
          description: "AgriSight could not reach the server. Check your internet connection, then reload.",
          bgColor: "bg-red-50 dark:bg-red-900/10",
          borderColor: "border-red-200 dark:border-red-800"
        };
      default:
        return {
          icon: <AlertTriangle className="h-16 w-16 text-gray-600" />,
          title: "Unexpected error",
          description: "This page hit an error it could not recover from. Reload the page to try again.",
          bgColor: "bg-gray-50 dark:bg-gray-900/10",
          borderColor: "border-gray-200 dark:border-gray-800"
        };
    }
  };

  const errorConfig = getErrorConfig(status);
  const finalTitle = title || errorConfig.title;
  const finalDescription = description || errorConfig.description;

  const handleRetry = () => {
    window.location.reload();
  };

  const handleGoHome = () => {
    const homePath = isAuthenticated ? getDefaultPath() : '/landing';
    navigate(homePath);
  };

  const handleGoBack = () => {
    if (window.history.length > 1) {
      navigate(-1);
    } else {
      const homePath = isAuthenticated ? getDefaultPath() : '/landing';
      navigate(homePath);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900 p-4">
      <Card className={`w-full max-w-2xl ${errorConfig.bgColor} ${errorConfig.borderColor}`}>
        <CardHeader className="text-center">
          <div className="mx-auto mb-6">
            {errorConfig.icon}
          </div>
          <CardTitle className="text-3xl text-gray-900 dark:text-white">
            {finalTitle}
          </CardTitle>
          <CardDescription className="text-lg text-gray-600 dark:text-gray-400 mt-2">
            {finalDescription}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-col sm:flex-row gap-3 justify-center">
            {showRetry && (
              <Button onClick={handleRetry} className="flex items-center">
                <RefreshCw className="h-4 w-4 mr-2" />
                Try again
              </Button>
            )}
            {showBack && (
              <Button 
                variant="outline" 
                onClick={handleGoBack}
                className="flex items-center"
              >
                <ArrowLeft className="h-4 w-4 mr-2" />
                Go back
              </Button>
            )}
            <Button 
              variant="outline" 
              onClick={handleGoHome}
              className="flex items-center"
            >
              <Home className="h-4 w-4 mr-2" />
              Go home
            </Button>
          </div>
          
          {import.meta.env.DEV && (
            <div className="mt-6 p-4 bg-gray-100 dark:bg-gray-800 rounded-lg">
              <h4 className="text-sm font-medium text-gray-900 dark:text-white mb-2">
                Debug Information:
              </h4>
              <div className="text-xs text-gray-600 dark:text-gray-400 space-y-1">
                <div>Status: {status}</div>
                <div>Path: {location.pathname}</div>
                <div>Timestamp: {new Date().toISOString()}</div>
                <div>User Agent: {navigator.userAgent}</div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default ErrorPage;
