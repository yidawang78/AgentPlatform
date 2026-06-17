import React, { forwardRef } from "react";
import { cn } from "~/utils";

const DEFAULT_LOADING_ANIMATION = 'agentplatform-loader';

const getBrandLoading = () => {
    const config = typeof window === 'undefined' ? undefined : (window as any).BRAND_CONFIG;
    const icon = config?.loadingIcon;
    const animation = config?.loadingAnimation;
    if (!icon) {
        return { icon: '', animation: animation || DEFAULT_LOADING_ANIMATION };
    }

    if (/^(https?:)?\/\//.test(icon) || icon.startsWith('data:') || icon.startsWith('blob:')) {
        return { icon, animation };
    }

    const baseUrl = __APP_ENV__?.BASE_URL || '';
    const normalizedIcon = icon.startsWith('/') ? icon : `/${icon}`;
    return { icon: `${baseUrl}${normalizedIcon}`, animation };
};

const hasSizeClass = (className?: string) => /\b(?:size-|w-|h-)/.test(className || '');

export const LoadingIcon = forwardRef<
    HTMLElement,
    React.HTMLAttributes<HTMLElement> & React.SVGProps<SVGSVGElement> & React.ImgHTMLAttributes<HTMLImageElement>
>(({ className, ...props }, ref) => {
    const { icon, animation } = getBrandLoading();

    if (icon) {
        return <img ref={ref as React.Ref<HTMLImageElement>} {...props} className={cn(animation, className)} src={icon} alt="" />;
    }

    return <div ref={ref as React.Ref<HTMLDivElement>} {...props} className={cn(animation, !hasSizeClass(className) && 'agentplatform-loader-default', className)} aria-hidden="true" />;
});
