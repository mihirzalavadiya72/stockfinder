export default function Card({ children }) {
  return (
    <div className="bg-[var(--card)] rounded-xl p-4 shadow-md">
      {children}
    </div>
  );
}