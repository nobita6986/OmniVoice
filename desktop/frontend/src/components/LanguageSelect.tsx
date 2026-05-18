import { useEngineStore } from "@/store/engineStore";

interface LanguageSelectProps {
  value: string;
  onChange: (value: string) => void;
  label?: string;
}

export default function LanguageSelect({
  value,
  onChange,
  label = "Language",
}: LanguageSelectProps) {
  const { languages } = useEngineStore();

  return (
    <div>
      <label className="block text-xs font-medium text-surface-300 mb-1.5">
        {label}
      </label>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="input-field text-sm"
      >
        <option value="">Auto Detect</option>
        {languages.map((lang) => (
          <option key={lang.code} value={lang.code}>
            {lang.name} ({lang.code})
          </option>
        ))}
      </select>
    </div>
  );
}
