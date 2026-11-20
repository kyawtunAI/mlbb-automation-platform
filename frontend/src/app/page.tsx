/**
 * page.tsx (home)
 * ---------------
 * A simple welcome page with a button that opens the dashboard.
 */

import Link from "next/link";

export default function Home() {
  return (
    <main className="mx-auto flex max-w-2xl flex-1 flex-col items-center justify-center px-4 py-20 text-center">
      <h1 className="text-3xl font-bold text-gray-900 sm:text-4xl">
        MLBB Account Automation Platform
      </h1>
      <p className="mt-4 text-gray-600">
        Manage your MLBB accounts, listings, and sales — all in one place.
      </p>
      <Link
        href="/dashboard"
        className="mt-8 rounded-md bg-blue-600 px-6 py-3 text-sm font-semibold text-white hover:bg-blue-700"
      >
        Open Dashboard →
      </Link>
    </main>
  );
}
