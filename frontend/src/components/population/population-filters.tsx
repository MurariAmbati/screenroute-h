// made by murari ambati
"use client";

export function PopulationFilters() {
  return (
    <div className="flex flex-wrap gap-4 rounded-xl border p-4">
      <label className="space-y-1">
        <span className="text-sm text-muted-foreground">State</span>
        <select className="rounded-md border px-3 py-2 text-sm">
          <option>All States</option>
          <option>California</option>
          <option>New York</option>
          <option>Texas</option>
          <option>Mississippi</option>
        </select>
      </label>
      <label className="space-y-1">
        <span className="text-sm text-muted-foreground">Metric</span>
        <select className="rounded-md border px-3 py-2 text-sm">
          <option>Mammography Rate</option>
          <option>Incidence Rate</option>
          <option>Mortality Rate</option>
          <option>Late-Stage %</option>
          <option>Travel Time</option>
        </select>
      </label>
      <label className="space-y-1">
        <span className="text-sm text-muted-foreground">Policy</span>
        <select className="rounded-md border px-3 py-2 text-sm">
          <option>ScreenRoute</option>
          <option>USPSTF</option>
          <option>ACS</option>
          <option>ACR</option>
          <option>NCCN</option>
        </select>
      </label>
    </div>
  );
}
