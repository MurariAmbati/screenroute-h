// made by murari ambati
export function Footer() {
  return (
    <footer className="border-t py-6">
      <div className="container flex flex-col items-center justify-between gap-4 md:flex-row">
        <p className="text-sm text-muted-foreground">
          ScreenRoute — Research prototype. Not for clinical use without
          physician oversight.
        </p>
        <p className="text-sm text-muted-foreground">
          MIT License &copy; {new Date().getFullYear()}
        </p>
      </div>
    </footer>
  );
}
