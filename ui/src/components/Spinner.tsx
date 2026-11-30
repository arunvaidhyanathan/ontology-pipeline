export const Spinner = ({ label = "Loading" }: { label?: string }) => (
  <span className="spinner" role="status"><span className="visually-hidden">{label}</span></span>
);
