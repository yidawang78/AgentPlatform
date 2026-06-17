

import { LoadingIcon } from "~/components/ui/icon/Loading";
import useLocalize from "~/hooks/useLocalize";

export default function MessageNodeRun({ data }) {

    const t = useLocalize()

    return <div className="py-1">
        <div className="rounded-sm">
            <div className="flex justify-between items-center px-4 py-2 cursor-pointer">
                <div className="flex items-center font-bold gap-2 text-sm">
                    {
                        <LoadingIcon className="size-5 shrink-0" />
                    }
                    <span>{data.message.name}</span>
                </div>
            </div>
        </div>
    </div>
};
