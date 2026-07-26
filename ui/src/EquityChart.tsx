import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { equitySeries } from "./demo";

const currency = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 2,
});

export default function EquityChart() {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart data={equitySeries} margin={{ top: 12, right: 10, left: -18, bottom: 0 }}>
        <defs>
          <linearGradient id="equityFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#52e4b4" stopOpacity={0.32} />
            <stop offset="100%" stopColor="#52e4b4" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="#18312c" vertical={false} strokeDasharray="2 6" />
        <XAxis
          dataKey="time"
          axisLine={false}
          tickLine={false}
          tick={{ fill: "#6f8b83", fontSize: 11 }}
        />
        <YAxis
          domain={[101000, 105000]}
          axisLine={false}
          tickLine={false}
          tick={{ fill: "#6f8b83", fontSize: 11 }}
          tickFormatter={(value) => `${Math.round(value / 1000)}k`}
        />
        <Tooltip
          contentStyle={{
            background: "#0d1a18",
            border: "1px solid #29453e",
            borderRadius: 8,
          }}
          formatter={(value) => currency.format(Number(value))}
        />
        <Area
          type="monotone"
          dataKey="value"
          stroke="#52e4b4"
          strokeWidth={2.5}
          fill="url(#equityFill)"
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
