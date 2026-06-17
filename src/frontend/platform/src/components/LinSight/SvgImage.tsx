import { useState } from 'react';
import { FileIcon } from '../bs-icons/file';


interface SvgImageProps {
  fileUrl: string;
  alt: string;
  className?: string;
}

export const SvgImage = ({ fileUrl, alt, className = "" }: SvgImageProps) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const fullUrl = `${__APP_ENV__.BASE_URL}${fileUrl}`;

  if (error) {
    return (
      <div className={`flex flex-col items-center justify-center ${className}`}>
        <FileIcon type="svg" className="size-10 text-gray-400" />
      </div>
    );
  }

  return (
    <div className={className}>
      {loading && (
        <div className="flex h-full w-full items-center justify-center">
          <FileIcon type="svg" className="size-10 opacity-50 animate-pulse" />
        </div>
      )}
      <img
        src={fullUrl}
        alt={alt}
        className={loading ? "hidden" : "h-auto w-full"}
        onLoad={() => setLoading(false)}
        onError={() => {
          setError(true);
          setLoading(false);
        }}
      />
    </div>
  );
};
