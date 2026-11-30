"use client";

import React, { useState } from "react";
import { GlassPanel, SectionHeading } from "@/components/ui/Glass";
import { LoadingPanel, ErrorPanel, EmptyPanel } from "@/components/ui/States";
import { useApi } from "@/lib/useApi";
import { getApiBase } from "@/lib/api";
import type { Product } from "@/lib/types";

export default function ProductsPage() {
  const { data: products, error, loading, reload } = useApi<Product[]>("/api/products");

  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("ALL");
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null);
  const [showAddModal, setShowAddModal] = useState(false);
  const [showAdjustModal, setShowAdjustModal] = useState(false);
  const [adjustQty, setAdjustQty] = useState(10);
  const [adjustReason, setAdjustReason] = useState("MANUAL_RESTOCK");

  // New product form state
  const [newSku, setNewSku] = useState("");
  const [newName, setNewName] = useState("");
  const [newCategory, setNewCategory] = useState("Enterprise Hardware");
  const [newCostPaise, setNewCostPaise] = useState("10000000");
  const [newSellingPaise, setNewSellingPaise] = useState("15000000");
  const [newStock, setNewStock] = useState("20");
  const [newMinMargin, setNewMinMargin] = useState("0.18");
  const [newMaxDiscount, setNewMaxDiscount] = useState("0.22");
  const [newDesc, setNewDesc] = useState("");

  const categories = ["ALL", ...Array.from(new Set(products?.map((p) => p.category) || []))];

  const filtered = products?.filter((p) => {
    const matchesCat = categoryFilter === "ALL" || p.category === categoryFilter;
    const matchesSearch =
      search === "" ||
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      p.sku.toLowerCase().includes(search.toLowerCase());
    return matchesCat && matchesSearch;
  });

  const handleCreateProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await fetch(`${getApiBase()}/api/products`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sku: newSku,
          name: newName,
          category: newCategory,
          cost_price_paise: parseInt(String(newCostPaise).replace(/,/g, "")) || 0,
          selling_price_paise: parseInt(String(newSellingPaise).replace(/,/g, "")) || 0,
          available_inventory: parseInt(String(newStock).replace(/,/g, "")) || 0,
          min_margin_pct: parseFloat(String(newMinMargin).replace(/,/g, "")) || 0.15,
          max_discount_pct: parseFloat(String(newMaxDiscount).replace(/,/g, "")) || 0.25,
          description: newDesc,
          is_bundle_eligible: true,
          is_active: true,
        }),
      });
      if (!res.ok) {
        const err = await res.json();
        alert("Failed to add product: " + (err.detail || "Unknown error"));
        return;
      }
      setShowAddModal(false);
      reload();
    } catch (e) {
      alert("Error: " + String(e));
    }
  };

  const handleAdjustInventory = async () => {
    if (!selectedProduct) return;
    try {
      const res = await fetch(`${getApiBase()}/api/products/${selectedProduct.id}/inventory`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          change_qty: adjustQty,
          reason: adjustReason,
        }),
      });
      if (!res.ok) {
        const err = await res.json();
        alert("Adjustment failed: " + (err.detail || "Unknown error"));
        return;
      }
      setShowAdjustModal(false);
      reload();
    } catch (e) {
      alert("Error: " + String(e));
    }
  };

  const handleDeleteProduct = async (pid: string) => {
    if (!confirm("Are you sure you want to delete this product?")) return;
    try {
      await fetch(`${getApiBase()}/api/products/${pid}`, { method: "DELETE" });
      reload();
    } catch (e) {
      alert("Delete failed: " + String(e));
    }
  };

  return (
    <div className="mx-auto w-full max-w-7xl space-y-6 p-4 lg:p-6">
      <div className="flex flex-col justify-between gap-4 border-b border-zinc-800 pb-5 sm:flex-row sm:items-center">
        <div>
          <SectionHeading hint="Verified B2B product matrix & inventory levels">
            Products & Inventory
          </SectionHeading>
          <p className="text-xs text-zinc-400">
            Authoritative source of stock and pricing floors. AI buyer agents never see cost prices or internal margin requirements.
          </p>
        </div>

        <button
          onClick={() => setShowAddModal(true)}
          className="rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-mono font-bold text-white hover:bg-emerald-500 shadow-[0_0_12px_rgba(16,185,129,0.3)]"
        >
          + Add New Product
        </button>
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 font-mono text-xs">
        <div className="flex items-center gap-2">
          <input
            type="text"
            placeholder="Search by SKU or name…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="rounded border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-zinc-200 placeholder:text-zinc-600 focus:border-emerald-500"
          />
        </div>

        <div className="flex items-center gap-1.5 overflow-x-auto">
          {categories.map((c) => (
            <button
              key={c}
              onClick={() => setCategoryFilter(c)}
              className={`rounded px-2.5 py-1 text-[0.7rem] transition-colors ${
                categoryFilter === c
                  ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                  : "bg-zinc-900 text-zinc-400 hover:text-zinc-200"
              }`}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      {loading && !products ? <LoadingPanel label="Loading catalog…" /> : null}
      {error ? <ErrorPanel message={error} /> : null}

      {/* Products Table */}
      <GlassPanel className="p-4 overflow-x-auto">
        {filtered && filtered.length > 0 ? (
          <table className="w-full text-left text-xs font-mono">
            <thead>
              <tr className="border-b border-zinc-800 text-zinc-400">
                <th className="pb-3 font-semibold">SKU & Product Name</th>
                <th className="pb-3 font-semibold">Category</th>
                <th className="pb-3 font-semibold">Cost Floor</th>
                <th className="pb-3 font-semibold">Base List Price</th>
                <th className="pb-3 font-semibold">Stock Level</th>
                <th className="pb-3 font-semibold">Min Margin</th>
                <th className="pb-3 font-semibold">Max Disc</th>
                <th className="pb-3 font-semibold text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-800/60">
              {filtered.map((p) => {
                const floorPrice = Math.ceil(p.cost_price_paise / (1 - p.min_margin_pct));
                return (
                  <tr key={p.id} className="hover:bg-zinc-800/40 transition-colors">
                    <td className="py-3">
                      <span className="font-bold text-zinc-200 block">{p.name}</span>
                      <span className="text-[0.65rem] text-zinc-500">{p.sku}</span>
                    </td>
                    <td className="py-3 text-zinc-400">{p.category}</td>
                    <td className="py-3 text-zinc-400">
                      <div>₹{(p.cost_price_paise / 100).toLocaleString("en-IN")}</div>
                      <span className="text-[0.65rem] text-emerald-400">
                        Floor: ₹{(floorPrice / 100).toLocaleString("en-IN")}
                      </span>
                    </td>
                    <td className="py-3 font-bold text-zinc-200">
                      ₹{(p.selling_price_paise / 100).toLocaleString("en-IN")}
                    </td>
                    <td className="py-3">
                      <span
                        className={`inline-block px-2 py-0.5 rounded text-[0.65rem] font-bold ${
                          p.available_inventory > 20
                            ? "bg-emerald-500/20 text-emerald-400"
                            : p.available_inventory > 0
                            ? "bg-amber-500/20 text-amber-400"
                            : "bg-rose-500/20 text-rose-400"
                        }`}
                      >
                        {p.available_inventory} units
                      </span>
                    </td>
                    <td className="py-3 text-zinc-300">{(p.min_margin_pct * 100).toFixed(0)}%</td>
                    <td className="py-3 text-zinc-300">{(p.max_discount_pct * 100).toFixed(0)}%</td>
                    <td className="py-3 text-right space-x-2">
                      <button
                        onClick={() => {
                          setSelectedProduct(p);
                          setShowAdjustModal(true);
                        }}
                        className="rounded border border-zinc-700 bg-zinc-800 px-2 py-1 text-[0.65rem] text-zinc-300 hover:bg-zinc-700"
                      >
                        Adjust Stock
                      </button>
                      <button
                        onClick={() => handleDeleteProduct(p.id)}
                        className="rounded border border-rose-900/40 bg-rose-950/20 px-2 py-1 text-[0.65rem] text-rose-400 hover:bg-rose-900/40"
                      >
                        Delete
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        ) : (
          <EmptyPanel title="No products found in catalog" />
        )}
      </GlassPanel>

      {/* Adjust Inventory Modal */}
      {showAdjustModal && selectedProduct ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="w-full max-w-md rounded-xl border border-zinc-700 bg-zinc-900 p-6 space-y-4 font-mono text-xs">
            <h3 className="text-sm font-bold text-zinc-100">
              Adjust Inventory: {selectedProduct.name}
            </h3>
            <p className="text-zinc-400 text-[0.7rem]">
              Current verified stock: <span className="font-bold text-zinc-200">{selectedProduct.available_inventory} units</span>
            </p>

            <div>
              <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">
                Quantity Change (e.g. +10 or -5):
              </label>
              <input
                type="number"
                value={adjustQty}
                onChange={(e) => setAdjustQty(parseInt(e.target.value) || 0)}
                className="w-full rounded border border-zinc-700 bg-zinc-800 p-2 text-zinc-200"
              />
            </div>

            <div>
              <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Reason:</label>
              <select
                value={adjustReason}
                onChange={(e) => setAdjustReason(e.target.value)}
                className="w-full rounded border border-zinc-700 bg-zinc-800 p-2 text-zinc-200"
              >
                <option value="MANUAL_RESTOCK">Manual Restock / Inbound Shipment</option>
                <option value="CYCLE_COUNT">Physical Cycle Count Correction</option>
                <option value="DAMAGED_WRITE_OFF">Damaged / RMA Write-Off</option>
                <option value="RESERVED_ALLOCATION">Special Allocation</option>
              </select>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                onClick={() => setShowAdjustModal(false)}
                className="rounded border border-zinc-700 px-3 py-1.5 text-zinc-400 hover:text-zinc-200"
              >
                Cancel
              </button>
              <button
                onClick={handleAdjustInventory}
                className="rounded bg-emerald-600 px-4 py-1.5 font-bold text-white hover:bg-emerald-500"
              >
                Apply Adjustment
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {/* Add Product Modal */}
      {showAddModal ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <form
            onSubmit={handleCreateProduct}
            className="w-full max-w-lg rounded-xl border border-zinc-700 bg-zinc-900 p-6 space-y-4 font-mono text-xs max-h-[90vh] overflow-y-auto"
          >
            <h3 className="text-sm font-bold text-zinc-100">Add New Product to Catalogue</h3>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">SKU:</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. HW-GPU-H200"
                  value={newSku}
                  onChange={(e) => setNewSku(e.target.value)}
                  className="w-full rounded border border-zinc-700 bg-zinc-800 p-2 text-zinc-200"
                />
              </div>
              <div>
                <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Category:</label>
                <input
                  type="text"
                  required
                  value={newCategory}
                  onChange={(e) => setNewCategory(e.target.value)}
                  className="w-full rounded border border-zinc-700 bg-zinc-800 p-2 text-zinc-200"
                />
              </div>
            </div>

            <div>
              <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Product Name:</label>
              <input
                type="text"
                required
                placeholder="Product title"
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                className="w-full rounded border border-zinc-700 bg-zinc-800 p-2 text-zinc-200"
              />
            </div>

            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Cost (Paise):</label>
                <input
                  type="number"
                  required
                  value={newCostPaise}
                  onChange={(e) => setNewCostPaise(e.target.value)}
                  className="w-full rounded border border-zinc-700 bg-zinc-800 p-2 text-zinc-200"
                />
              </div>
              <div>
                <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">List Price (Paise):</label>
                <input
                  type="number"
                  required
                  value={newSellingPaise}
                  onChange={(e) => setNewSellingPaise(e.target.value)}
                  className="w-full rounded border border-zinc-700 bg-zinc-800 p-2 text-zinc-200"
                />
              </div>
              <div>
                <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Initial Stock:</label>
                <input
                  type="number"
                  required
                  value={newStock}
                  onChange={(e) => setNewStock(e.target.value)}
                  className="w-full rounded border border-zinc-700 bg-zinc-800 p-2 text-zinc-200"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Min Margin (0.15 = 15%):</label>
                <input
                  type="number"
                  step="0.01"
                  value={newMinMargin}
                  onChange={(e) => setNewMinMargin(e.target.value)}
                  className="w-full rounded border border-zinc-700 bg-zinc-800 p-2 text-zinc-200"
                />
              </div>
              <div>
                <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Max Disc (0.25 = 25%):</label>
                <input
                  type="number"
                  step="0.01"
                  value={newMaxDiscount}
                  onChange={(e) => setNewMaxDiscount(e.target.value)}
                  className="w-full rounded border border-zinc-700 bg-zinc-800 p-2 text-zinc-200"
                />
              </div>
            </div>

            <div>
              <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Description:</label>
              <textarea
                rows={2}
                value={newDesc}
                onChange={(e) => setNewDesc(e.target.value)}
                className="w-full rounded border border-zinc-700 bg-zinc-800 p-2 text-zinc-200"
              />
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowAddModal(false)}
                className="rounded border border-zinc-700 px-3 py-1.5 text-zinc-400 hover:text-zinc-200"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="rounded bg-emerald-600 px-4 py-1.5 font-bold text-white hover:bg-emerald-500"
              >
                Create Product
              </button>
            </div>
          </form>
        </div>
      ) : null}
    </div>
  );
}
