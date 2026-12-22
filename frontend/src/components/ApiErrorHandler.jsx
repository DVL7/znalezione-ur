
import { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

export default function ApiErrorHandler() {
  const navigate = useNavigate();

  useEffect(() => {
    function handleApiError(event) {
      const status = event.detail?.status;

      if (status === 401) {
        navigate('/401');
      } else if (status === 403) {
        navigate('/403');
      } else if (status === 404) {
        navigate('/404');
      } else if (status >= 500) {
        navigate('/500');
      }
    }

    window.addEventListener('api:error', handleApiError);

    return () => {
      window.removeEventListener('api:error', handleApiError);
    };
  }, [navigate]);

  return null;
}
