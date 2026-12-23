import { Link } from "react-router";
import { usePaymentSearch } from "@/features/payments/queries";

/** The error names the case that holds a payment but not its address, so this looks it up. */
export function HoldingCase({ reference }: { reference: string }) {
  const search = usePaymentSearch({ reference }, 1);
  const holder = search.data?.items[0]?.linked_case;
  if (!holder) return null;
  return (
    <p>
      <Link to={`/cases/${holder.id}`} className="link">
        Continue in {holder.reference}
      </Link>
    </p>
  );
}
