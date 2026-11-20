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
      <div className="mt-8 flex gap-3">
        <Link
          href="/login"
          className="rounded-md bg-blue-600 px-6 py-3 text-sm font-semibold text-white hover:bg-blue-700"
        >
          Log in
        </Link>
        <Link
          href="/signup"
          className="rounded-md border border-gray-300 px-6 py-3 text-sm font-semibold text-gray-700 hover:bg-gray-100"
        >
          Sign up
        </Link>
      </div>
    </main>
  );
}
