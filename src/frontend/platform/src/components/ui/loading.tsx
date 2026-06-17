import { HTMLAttributes } from "react";
import { cname } from "../bs-ui/utils";

type LoadingProps = HTMLAttributes<HTMLDivElement> & {
  strokeWidth?: number;
};

const hasSizeClass = (className?: string) => /\b(?:size-|w-|h-)/.test(className || '');

export const Loading = ({ className, strokeWidth: _strokeWidth, ...props }: LoadingProps) => (
  <div
    {...props}
    className={cname('agentplatform-loader', !hasSizeClass(className) && 'agentplatform-loader-default', className)}
    aria-hidden="true"
  />
);
export default Loading;
