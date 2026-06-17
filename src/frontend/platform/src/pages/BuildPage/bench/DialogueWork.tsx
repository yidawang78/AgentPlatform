// DialogueWork.tsx
import { useState } from "react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/bs-ui/tabs";
import { useTranslation } from 'react-i18next';
import Index from "./index";
import LingSiWork from "./LingSiWork";

export default function DialogueWork({ formData: parentFormData, setFormData: parentSetFormData }) {
  const { t } = useTranslation();
  const [localFormData, setLocalFormData] = useState(null); // 用于共享数据

  // 使用传入的formData，如果没有则使用本地状态
  const formData = parentFormData !== undefined ? parentFormData : localFormData;
  const setFormData = parentSetFormData || setLocalFormData;

  return (
    <div className="w-full h-full px-2 pt-4 relative">
      <Tabs defaultValue="daily" className="w-full mb-[40px]">
        <TabsList className="">
          <TabsTrigger value="daily">{t('tabs.daily')}</TabsTrigger>
          <TabsTrigger value="linsight">{t('tabs.linsight')}</TabsTrigger>
        </TabsList>
        <TabsContent value="daily">
          <Index formData={formData} setFormData={setFormData} />
        </TabsContent>
        <TabsContent value="linsight">
          <LingSiWork formData={formData} setFormData={setFormData} />
        </TabsContent>
      </Tabs>
    </div>
  );
} 