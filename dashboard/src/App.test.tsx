import { fireEvent, render, screen } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";

const data = JSON.parse(readFileSync(resolve(__dirname, "../public/data/results.json"), "utf8"));

afterEach(() => vi.unstubAllGlobals());

const serve = (status: number, body: unknown) =>
  vi.stubGlobal("fetch", vi.fn(async () => ({ ok: status < 400, status, json: async () => body })));

describe("dashboard", () => {
  it("lists the firms and opens one to what its adapter learned", async () => {
    serve(200, data);
    render(<App />);
    const rows = await screen.findAllByRole("button", { expanded: false });
    fireEvent.click(rows[0]!);
    expect(await screen.findByText("What the adapter learned from 52 labels")).toBeTruthy();
  });

  it("shows the access comparison and the claims", async () => {
    serve(200, data);
    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: "Access" }));
    expect(await screen.findByText("A service account")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Claims" }));
    expect(await screen.findByText(/held on the/)).toBeTruthy();
  });

  it("says what to run when there are no results, and offers a retry on errors", async () => {
    serve(404, {});
    const { unmount } = render(<App />);
    expect(await screen.findByText("No results yet")).toBeTruthy();
    unmount();
    serve(500, {});
    render(<App />);
    expect(await screen.findByRole("alert")).toBeTruthy();
  });
});
