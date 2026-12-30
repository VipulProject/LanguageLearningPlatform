export function Icon({ name }) {
  const common = {
    width: 18,
    height: 18,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.8,
    strokeLinecap: "round",
    strokeLinejoin: "round",
    "aria-hidden": true,
  };
  const paths = {
    home: <path d="M4 11.5 12 4l8 7.5V20a1 1 0 0 1-1 1h-5v-6H10v6H5a1 1 0 0 1-1-1z" />,
    book: <path d="M5 5.5A2.5 2.5 0 0 1 7.5 3H20v16H7.5A2.5 2.5 0 0 0 5 21.5zM5 5.5V21" />,
    courses: <path d="M4 7h16M4 12h16M4 17h10" />,
    progress: <path d="M4 19V10M10 19V5M16 19v-7M22 19H2" />,
    assess: <path d="M8 4h8l1 3H7zM7 7l1.2 12h7.6L17 7M9.5 11h5M9.5 15h5" />,
    prep: (
      <>
        <path d="M6 3.5h8l4 4V20a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V4.5a1 1 0 0 1 1-1z" />
        <path d="M14 3.5V8h4.5" />
        <path d="M8 12h6M8 16h3" />
      </>
    ),
    profile: <path d="M12 12a4 4 0 1 0-4-4 4 4 0 0 0 4 4zm-7 8a7 7 0 0 1 14 0" />,
    settings: <path d="M12 15.5a3.5 3.5 0 1 0-3.5-3.5 3.5 3.5 0 0 0 3.5 3.5zM4.8 12h1.6M17.6 12h1.6M12 4.8v1.6M12 17.6v1.6M6.4 6.4l1.1 1.1M16.5 16.5l1.1 1.1M17.6 6.4l-1.1 1.1M7.5 16.5l-1.1 1.1" />,
    admin: <path d="M12 3 5 6v6c0 4.2 2.8 7.2 7 9 4.2-1.8 7-4.8 7-9V6z" />,
    out: <path d="M10 7V5H4v14h6v-2M10 12h10M16 8l4 4-4 4" />,
    menu: (
      <>
        <path d="M4 7h16" />
        <path d="M4 12h16" />
        <path d="M4 17h16" />
      </>
    ),
    close: (
      <>
        <path d="M6 6l12 12" />
        <path d="M18 6 6 18" />
      </>
    ),
    search: (
      <>
        <circle cx="11" cy="11" r="6.5" />
        <path d="M16 16.5 20 20.5" />
      </>
    ),
    check: <path d="M5 12.5 9.2 17 19 7" />,
    layers: (
      <>
        <path d="M12 3 3 8l9 5 9-5-9-5z" />
        <path d="m3 12 9 5 9-5" />
        <path d="m3 16 9 5 9-5" />
      </>
    ),
    cap: (
      <>
        <path d="M3 10.5 12 6l9 4.5-9 4.5-9-4.5z" />
        <path d="M7 12.2v4.1c0 .8 2.2 2.2 5 2.2s5-1.4 5-2.2v-4.1" />
        <path d="M21 10.5v5" />
      </>
    ),
    chevron: <path d="m9 6 6 6-6 6" />,
    sprout: (
      <>
        <path d="M12 21V11" />
        <path d="M12 13c-4 0-6-3-6-6 4 0 6 2 6 6z" />
        <path d="M12 11c4 0 6-3 6-6-4 0-6 2-6 6z" />
      </>
    ),
    star: <path d="m12 3.5 2.4 4.9 5.4.8-3.9 3.8.9 5.4L12 16.8 7.2 18.4l.9-5.4L4.2 9.2l5.4-.8z" />,
  };
  return <svg {...common}>{paths[name]}</svg>;
}
