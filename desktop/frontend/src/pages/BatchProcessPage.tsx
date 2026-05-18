import { useState } from "react";
import { Layers, Plus, Trash2, Play } from "lucide-react";

export default function BatchProcessPage() {
  const [items, setItems] = useState<string[]>([""]);

  const addItem = () => setItems([...items, ""]);
  const removeItem = (index: number) => setItems(items.filter((_, i) => i !== index));
  const updateItem = (index: number, value: string) => {
    const newItems = [...items];
    newItems[index] = value;
    setItems(newItems);
  };

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Batch Process</h2>
        <p className="text-sm text-surface-400 mt-1">
          Generate multiple audio files at once
        </p>
      </div>

      <div className="card space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-medium text-white">Text Items ({items.length})</h3>
          <button onClick={addItem} className="btn-secondary text-xs flex items-center gap-1">
            <Plus className="w-3 h-3" />
            Add
          </button>
        </div>

        {items.map((item, index) => (
          <div key={index} className="flex gap-2">
            <span className="text-xs text-surface-500 pt-2.5 w-6">{index + 1}.</span>
            <input
              type="text"
              value={item}
              onChange={(e) => updateItem(index, e.target.value)}
              placeholder="Enter text to synthesize..."
              className="input-field text-sm flex-1"
            />
            {items.length > 1 && (
              <button onClick={() => removeItem(index)} className="p-2 text-surface-400 hover:text-red-400">
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        ))}

        <button disabled className="btn-primary w-full flex items-center justify-center gap-2 mt-4">
          <Play className="w-4 h-4" />
          Generate All ({items.filter((t) => t.trim()).length} items)
        </button>
      </div>

      <div className="card flex flex-col items-center py-8">
        <Layers className="w-8 h-8 text-surface-600 mb-2" />
        <p className="text-xs text-surface-400">Batch results will appear here</p>
      </div>
    </div>
  );
}
