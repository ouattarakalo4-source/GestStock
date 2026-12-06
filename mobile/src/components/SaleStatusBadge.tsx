import { Badge } from '@/components/ui';
import type { Sale } from '@/db/repo';
import { colors } from '@/theme';

export function SaleStatusBadge({ sale }: { sale: Sale }) {
  if (sale.status === 'CANCELLED') return <Badge label="Annulée" color={colors.grey} />;
  return sale.payment_status === 'PAID' ? <Badge label="Payée" color={colors.success} /> : <Badge label="Non payée" color={colors.warning} />;
}
