import { Button } from "./Button";

interface Props {
  label: string;
  page: number;
  pageSize: number;
  total: number;
  onChange: (page: number) => void;
}

export function Pagination({ label, page, pageSize, total, onChange }: Props) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (pages === 1) return null;
  const first = (page - 1) * pageSize + 1;
  return (
    <nav aria-label={label} className="flex flex-wrap items-center gap-x-4 gap-y-2 py-3">
      <p className="mr-auto text-soft">
        {first} to {Math.min(total, page * pageSize)} of {total}
      </p>
      <p>
        Page {page} of {pages}
      </p>
      <div className="flex gap-2">
        <Button
          disabled={page <= 1}
          onClick={() => {
            onChange(page - 1);
          }}
        >
          Previous
        </Button>
        <Button
          disabled={page >= pages}
          onClick={() => {
            onChange(page + 1);
          }}
        >
          Next
        </Button>
      </div>
    </nav>
  );
}
