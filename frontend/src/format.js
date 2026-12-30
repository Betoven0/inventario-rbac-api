const money = new Intl.NumberFormat("es-MX", { style: "currency", currency: "MXN" });
const dateTime = new Intl.DateTimeFormat("es-MX", { dateStyle: "medium", timeStyle: "short" });

export const formatMoney = (value) => money.format(value);

// SQLite devuelve la fecha en UTC pero sin indicarlo; sin la "Z" saldría con otra hora
export function formatDate(value) {
  const hasZone = /(Z|[+-]\d{2}:\d{2})$/.test(value);
  return dateTime.format(new Date(hasZone ? value : `${value}Z`));
}
