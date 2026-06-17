import React, { forwardRef } from "react";
import Schedule from "./Schedule.svg?react";

export const ScheduleIcon = forwardRef<
    SVGSVGElement & { className: any },
    React.PropsWithChildren<{ className?: string }>
>(({ className, ...props }, ref) => {
    return <Schedule ref={ref} {...props} className={className || ''} />;
});

