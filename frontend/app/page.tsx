"use client";

import { useEffect, useState } from "react";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";

type Person = {
  personal_code: string;
  has_debt: boolean;
  credit_modifier: number;
};

type LoanDecision = {
  approved: boolean;
  amount: number | null;
  period: number | null;
  reason: string;
};

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function Home() {
  const [persons, setPersons] = useState<Person[]>([]);
  const [selectedCode, setSelectedCode] = useState<string>("");
  const [loanAmount, setLoanAmount] = useState("5000");
  const [loanPeriod, setLoanPeriod] = useState("24");
  const [decision, setDecision] = useState<LoanDecision | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetch(`${API_URL}/dashboard`)
      .then((r) => r.json())
      .then(setPersons)
      .catch(() => setError("Failed to load applicants from API."));
  }, []);

  const selectedPerson = persons.find((p) => p.personal_code === selectedCode);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setDecision(null);
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/decide`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          personal_code: selectedCode,
          loan_amount: Number(loanAmount),
          loan_period: Number(loanPeriod),
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.detail ?? "Request failed.");
      } else {
        setDecision(data);
      }
    } catch {
      setError("Network error — is the API running?");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-background p-4 flex flex-col items-center">
      <div className="w-full max-w-md mt-8 flex flex-col gap-4">
        <h1 className="text-2xl font-semibold tracking-tight">Loan Decision Engine</h1>

        <Card>
          <CardContent className="pt-6">
            <form onSubmit={handleSubmit} className="flex flex-col gap-5">

              {/* Applicant select */}
              <div className="flex flex-col gap-1.5">
                <Label>Applicant</Label>
                <Select value={selectedCode} onValueChange={setSelectedCode}>
                  <SelectTrigger className="w-full">
                    <SelectValue placeholder="Select applicant..." />
                  </SelectTrigger>
                  <SelectContent>
                    {persons.map((p) => (
                      <SelectItem key={p.personal_code} value={p.personal_code}>
                        {p.personal_code}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>

                {/* Person details */}
                {selectedPerson && (
                  <div className="flex gap-3 text-xs text-muted-foreground mt-1">
                    <span>Code: <strong>{selectedPerson.personal_code}</strong></span>
                    <span>Debt: <strong>{selectedPerson.has_debt ? "yes" : "no"}</strong></span>
                    <span>Modifier: <strong>{selectedPerson.credit_modifier}</strong></span>
                  </div>
                )}
              </div>

              {/* Loan amount */}
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="amount">Loan Amount (€)</Label>
                <Input
                  id="amount"
                  type="number"
                  min={2000}
                  max={10000}
                  step={100}
                  value={loanAmount}
                  onChange={(e) => setLoanAmount(e.target.value)}
                  placeholder="2000 – 10000"
                />
              </div>

              {/* Loan period */}
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="period">Loan Period (months)</Label>
                <Input
                  id="period"
                  type="number"
                  min={12}
                  max={60}
                  value={loanPeriod}
                  onChange={(e) => setLoanPeriod(e.target.value)}
                  placeholder="12 – 60"
                />
              </div>

              <Button type="submit" disabled={!selectedCode || loading} className="w-full">
                {loading ? "Calculating..." : "Get Decision"}
              </Button>
            </form>
          </CardContent>
        </Card>

        {/* Error */}
        {error && (
          <Card className="border-destructive">
            <CardContent className="pt-4 text-destructive text-sm">{error}</CardContent>
          </Card>
        )}

        {/* Result */}
        {decision && (
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className={decision.approved ? "text-green-600" : "text-destructive"}>
                {decision.approved ? "Approved" : "Rejected"}
              </CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col gap-1 text-sm">
              {decision.amount != null && (
                <p>Amount: <strong>{decision.amount.toLocaleString()} €</strong></p>
              )}
              {decision.period != null && (
                <p>Period: <strong>{decision.period} months</strong></p>
              )}
              <p className="text-muted-foreground mt-1">{decision.reason}</p>
            </CardContent>
          </Card>
        )}
      </div>
    </main>
  );
}
