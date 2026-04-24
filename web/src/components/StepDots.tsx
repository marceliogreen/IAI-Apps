interface StepDotsProps {
  total: number;
  current: number;
}

export function StepDots({ total, current }: StepDotsProps) {
  return (
    <div className="flex items-center gap-2">
      {Array.from({ length: total }, (_, index) => {
        const step = index + 1;
        const active = step === current;
        const completed = step < current;
        return (
          <span
            key={step}
            className={`h-2.5 w-2.5 rounded-full border transition ${
              active
                ? "border-teal bg-teal"
                : completed
                  ? "border-gold bg-goldSoft"
                  : "border-line bg-white/30"
            }`}
          />
        );
      })}
    </div>
  );
}
