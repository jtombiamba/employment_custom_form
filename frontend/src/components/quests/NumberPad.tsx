interface NumberPadProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  disabled?: boolean;
}

const DIGITS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"];

export function NumberPad({ value, onChange, onSubmit, disabled }: NumberPadProps) {
  const press = (digit: string) => {
    if (value.length >= 6) return;
    onChange(value + digit);
  };

  const backspace = () => onChange(value.slice(0, -1));

  return (
    <div className="space-y-3">
      <div className="mx-auto flex h-16 w-40 items-center justify-center rounded-2xl border-4 border-[#8ECAE6] bg-white text-3xl font-bold text-gray-900">
        {value || "?"}
      </div>
      <div className="grid grid-cols-3 gap-2">
        {DIGITS.map((digit) => (
          <button
            key={digit}
            onClick={() => press(digit)}
            disabled={disabled}
            className="rounded-full bg-white py-3 text-2xl font-bold text-gray-800 shadow-md ring-2 ring-[#8ECAE6] hover:bg-[#eef7fb] active:scale-95 disabled:opacity-50"
          >
            {digit}
          </button>
        ))}
        <button
          onClick={backspace}
          disabled={disabled}
          className="rounded-full bg-[#FFD166] py-3 text-lg font-bold text-gray-800 shadow-md ring-2 ring-amber-300 hover:bg-amber-200 active:scale-95 disabled:opacity-50"
        >
          ⌫
        </button>
        <button
          onClick={onSubmit}
          disabled={disabled || value === ""}
          className="rounded-full bg-[#FF8C7A] py-3 text-lg font-bold text-white shadow-md ring-2 ring-rose-300 hover:bg-[#f57b68] active:scale-95 disabled:opacity-50"
        >
          Valider
        </button>
      </div>
    </div>
  );
}
