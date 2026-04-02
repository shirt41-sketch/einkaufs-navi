import React from "react";
import { NavLink } from "react-router-dom";

const items = [
  { to: "/", icon: "\u{1F3E0}", label: "Start" },
  { to: "/upload", icon: "\u{1F4F7}", label: "Scan" },
  { to: "/items", icon: "\u{1F4CB}", label: "Artikel" },
  { to: "/recommendation", icon: "\u{1F4A1}", label: "Empfehlung" },
];

export default function NavBar() {
  return (
    <nav className="bottom-nav">
      {items.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          end={item.to === "/"}
          className={({ isActive }) =>
            `nav-item${isActive ? " active" : ""}`
          }
        >
          <span className="nav-icon">{item.icon}</span>
          <span className="nav-label">{item.label}</span>
        </NavLink>
      ))}
    </nav>
  );
}
