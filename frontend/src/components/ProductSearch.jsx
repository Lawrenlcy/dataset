import React, { useState, useEffect, useRef } from 'react';
import { Search, Plus, Package } from 'lucide-react';
import { BrutInput, BrutButton, TOKENS } from './BrutUI';

export default function ProductSearch({ onSelect, onCreateNew, auth, products: externalProducts, leaderId }) {
  const [searchTerm, setSearchTerm] = useState('');
  const [products, setProducts] = useState([]);
  const [filteredProducts, setFilteredProducts] = useState([]);
  const [showDropdown, setShowDropdown] = useState(false);
  const [showCreateNew, setShowCreateNew] = useState(false);
  const dropdownRef = useRef(null);

  // 如果父组件传入了商品列表，使用传入的列表
  useEffect(() => {
    if (externalProducts && externalProducts.length > 0) {
      setProducts(externalProducts);
    } else {
      loadProducts();
    }
  }, [externalProducts]);

  useEffect(() => {
    // 点击外部关闭下拉框
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  useEffect(() => {
    if (searchTerm.trim()) {
      const filtered = products.filter(p => 
        p.name.toLowerCase().includes(searchTerm.toLowerCase())
      );
      setFilteredProducts(filtered);
      setShowDropdown(true);
      setShowCreateNew(filtered.length === 0);
    } else {
      // 没有输入时，显示所有商品
      setFilteredProducts(products);
      setShowDropdown(false); // 默认不展开，点击输入框时展开
      setShowCreateNew(false);
    }
  }, [searchTerm, products]);

  const loadProducts = async () => {
    try {
      // 如果有 leaderId，只加载该团长的商品
      let url = '/api/v1/catalog/products';
      if (leaderId) {
        url += `?leader_id=${leaderId}`;
      }
      
      const headers = {};
      if (auth?.token) {
        headers.Authorization = `Bearer ${auth.token}`;
      }
      
      const response = await fetch(url, { headers });
      const data = await response.json();
      setProducts(data);
    } catch (err) {
      console.error('加载商品失败:', err);
    }
  };

  const handleSelectProduct = (product) => {
    setSearchTerm(product.name);
    setShowDropdown(false);
    onSelect(product);
  };

  const handleCreateNew = () => {
    onCreateNew(searchTerm);
    setShowDropdown(false);
  };

  const handleInputFocus = () => {
    // 点击输入框时，如果有商品就显示列表
    if (products.length > 0) {
      setShowDropdown(true);
      if (!searchTerm.trim()) {
        setFilteredProducts(products);
      }
    }
  };

  return (
    <div ref={dropdownRef} className="relative">
      <div className="relative">
        <BrutInput
          label="搜索或新建商品"
          value={searchTerm}
          onChange={setSearchTerm}
          onFocus={handleInputFocus}
          placeholder="点击查看所有商品或输入搜索..."
        />
        <Search className="absolute right-3 top-9 text-gray-400" size={20} />
      </div>

      {/* 下拉列表 */}
      {showDropdown && (
        <div className={`absolute z-50 w-full mt-2 bg-white ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowLg} max-h-80 overflow-y-auto`}>
          {filteredProducts.length > 0 ? (
            <>
              <div className="p-2 bg-gray-100 font-bold text-xs uppercase border-b-2 border-black">
                找到 {filteredProducts.length} 个商品
              </div>
              {filteredProducts.map(product => (
                <div
                  key={product.id}
                  onClick={() => handleSelectProduct(product)}
                  className="p-3 hover:bg-gray-100 cursor-pointer border-b border-gray-200 transition-colors"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <Package size={20} />
                      <div>
                        <div className="font-bold">{product.name}</div>
                        <div className="text-xs text-gray-600">
                          拼团价: ¥{product.group_price} | 原价: ¥{product.price}
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </>
          ) : null}

          {/* 新建商品选项 */}
          {showCreateNew && searchTerm.trim() && (
            <div
              onClick={handleCreateNew}
              className="p-4 hover:bg-green-50 cursor-pointer border-t-2 border-black transition-colors"
            >
              <div className="flex items-center gap-3">
                <div className={`p-2 ${TOKENS.borderThin} ${TOKENS.radius} bg-green-400`}>
                  <Plus size={20} />
                </div>
                <div>
                  <div className="font-black text-green-700">新建商品</div>
                  <div className="text-sm">创建: "{searchTerm}"</div>
                </div>
              </div>
            </div>
          )}

          {!showCreateNew && filteredProducts.length === 0 && (
            <div className="p-4 text-center text-gray-500">
              未找到匹配的商品
            </div>
          )}
        </div>
      )}
    </div>
  );
}
