import { motion } from "framer-motion";

interface AttackButtonProps {
  loading: boolean;
  onClick: () => void;
}

export function AttackButton({ loading, onClick }: AttackButtonProps) {
  return (
    <motion.button
      type="button"
      whileTap={{ scale: 0.98 }}
      animate={loading ? { boxShadow: "0 0 0 0 rgba(15,92,99,0.6)" } : { boxShadow: "0 0 0 8px rgba(15,92,99,0)" }}
      transition={{ duration: 1.2, repeat: loading ? Infinity : 0 }}
      onClick={onClick}
      disabled={loading}
      className="mt-3 inline-flex w-full items-center justify-center rounded-xl bg-teal px-4 py-3 font-sans text-base font-semibold text-ivory disabled:cursor-not-allowed disabled:opacity-70"
    >
      {loading ? (
        <span className="inline-flex items-center gap-2">
          <span className="h-4 w-4 animate-spin rounded-full border-2 border-ivory border-t-transparent" />
          Running attack...
        </span>
      ) : (
        "Run Attack"
      )}
    </motion.button>
  );
}
