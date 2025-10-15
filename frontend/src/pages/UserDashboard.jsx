import React, { useState, useEffect } from 'react';
import { ShoppingCart, Clock, User, LogOut, Package, ChevronRight, Lock } from 'lucide-react';
import { BrutButton, BrutTag, Panel, BrutInput, BrutCard, TOKENS } from '../components/BrutUI';
import { authApi, groupEventApi, orderApi, userApi, catalogApi } from '../utils/api';

export default function UserDashboard() {
  const [auth, setAuth] = useState(null);
  const [phone, setPhone] = useState('18800001234');
  const [password, setPassword] = useState('123456');
  const [events, setEvents] = useState([]);
  const [allEvents, setAllEvents] = useState([]); // 存储所有活动
  const [products, setProducts] = useState([]); // 所有商品
  const [allProducts, setAllProducts] = useState([]); // 存储所有商品
  const [categories, setCategories] = useState([]); // 品类列表
  const [selectedCategory, setSelectedCategory] = useState(null); // 选中的品类（热门拼单）
  const [selectedProductCategory, setSelectedProductCategory] = useState(null); // 选中的品类（商品浏览）
  const [orders, setOrders] = useState([]);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [selectedOrder, setSelectedOrder] = useState(null);
  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [paymentMethod, setPaymentMethod] = useState('wechat');
  const [currentPasswordInput, setCurrentPasswordInput] = useState('');
  const [newPasswordInput, setNewPasswordInput] = useState('');
  const [confirmPasswordInput, setConfirmPasswordInput] = useState('');
  const [accountMessage, setAccountMessage] = useState('');
  const [passwordLoading, setPasswordLoading] = useState(false);
  const [showPasswordModal, setShowPasswordModal] = useState(false);
  const [showJoinModal, setShowJoinModal] = useState(false);
  const [joinEvent, setJoinEvent] = useState(null);
  const [joinQty, setJoinQty] = useState(1);
  const [joinPickup, setJoinPickup] = useState(null);
  const [pickupOptions, setPickupOptions] = useState([]);
  const [joinLoading, setJoinLoading] = useState(false);
  const [joinError, setJoinError] = useState('');
  const [showOrderDetail, setShowOrderDetail] = useState(false);
  const [selectedOrderDetail, setSelectedOrderDetail] = useState(null);
  const [activeTab, setActiveTab] = useState('products'); // 'products', 'events', 'orders'
  const [showLoginModal, setShowLoginModal] = useState(false);

  useEffect(() => {
    loadEvents();
    loadCategories();
    loadProducts();
  }, []);

  useEffect(() => {
    if (auth?.token) {
      loadOrders();
    }
  }, [auth]);

  // 品类筛选变化时过滤活动
  useEffect(() => {
    if (selectedCategory) {
      // 按品类筛选
      setEvents(allEvents.filter(e => e.product?.category_id === selectedCategory));
    } else {
      // 显示所有活动
      setEvents(allEvents);
    }
  }, [selectedCategory, allEvents]);

  // 商品品类筛选
  useEffect(() => {
    if (selectedProductCategory) {
      setProducts(allProducts.filter(p => p.category_id === selectedProductCategory));
    } else {
      setProducts(allProducts);
    }
  }, [selectedProductCategory, allProducts]);

  const loadEvents = async () => {
    try {
      const data = await groupEventApi.list();
      // 显示所有待成团的活动
      setAllEvents(data);
      setEvents(data);
    } catch (err) {
      setMessage(`加载拼单失败: ${err.message}`);
    }
  };

  const loadCategories = async () => {
    try {
      const data = await catalogApi.getCategories();
      setCategories(data);
    } catch (err) {
      console.error('加载品类失败:', err);
    }
  };

  const loadProducts = async () => {
    try {
      const data = await catalogApi.list(null, { status: 'on' });
      setAllProducts(data);
      setProducts(data);
    } catch (err) {
      console.error('加载商品失败:', err);
    }
  };

  const loadOrders = async () => {
    try {
      const data = await orderApi.list(auth.token);
      setOrders(data);
    } catch (err) {
      setMessage(`加载订单失败: ${err.message}`);
    }
  };

  const handleRegister = async () => {
    setLoading(true);
    try {
      await authApi.register(phone, password, `用户-${phone.slice(-4)}`);
      setMessage('注册成功，请登录');
    } catch (err) {
      setMessage(`注册失败: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleLogin = async () => {
    setLoading(true);
    try {
      const data = await authApi.login(phone, password);
      setAuth({ token: data.access_token, phone });
      setMessage('登录成功');
      setAccountMessage('');
      // 登录成功后关闭弹窗
      setTimeout(() => {
        setShowLoginModal(false);
        setMessage('');
      }, 1000);
    } catch (err) {
      setMessage(`登录失败: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleJoin = async (event) => {
    if (!auth) {
      setMessage('请先登录');
      window.alert('请登录后进行参团');
      return;
    }
    setJoinEvent(event);
    setJoinQty(1);
    setJoinPickup(null);
    setJoinError('');
    setJoinLoading(true);
    try {
      const points = await groupEventApi.getPickupPoints(event.id);
      setPickupOptions(points);
      if (points.length === 1) {
        setJoinPickup(points[0].id);
      }
    } catch (err) {
      setPickupOptions([]);
      setJoinError(`加载自提点失败: ${err.message}`);
    } finally {
      setJoinLoading(false);
      setShowJoinModal(true);
    }
  };

  const handleConfirmJoin = async () => {
    if (!auth || !joinEvent) {
      setJoinError('请先登录');
      return;
    }
    if (pickupOptions.length > 0 && !joinPickup) {
      setJoinError('请选择自提点');
      return;
    }
    if (joinQty <= 0) {
      setJoinError('数量必须大于 0');
      return;
    }

    setJoinLoading(true);
    setJoinError('');
    try {
      await groupEventApi.join(joinEvent.id, { qty: joinQty, pickup_point_id: joinPickup }, auth.token);
      setMessage('参团成功，请前往订单支付');
      setShowJoinModal(false);
      setJoinEvent(null);
      setPickupOptions([]);
      setJoinQty(1);
      setJoinPickup(null);
      await loadOrders();
      await loadEvents();
    } catch (err) {
      setJoinError(err.message);
    } finally {
      setJoinLoading(false);
    }
  };

  const maxJoinQty = joinEvent
    ? Math.max(
        1,
        Math.min(
          joinEvent.limit_per_user || 1,
          Math.max(joinEvent.required_qty - joinEvent.current_qty, 1),
        ),
      )
    : 1;

  const clampJoinQty = (value) => {
    const numeric = parseInt(value, 10);
    if (Number.isNaN(numeric) || numeric <= 0) {
      return 1;
    }
    return Math.max(1, Math.min(numeric, maxJoinQty));
  };

  const handleShowPayment = (order) => {
    setSelectedOrder(order);
    setShowPaymentModal(true);
  };

  const handleCancelOrder = async (orderId) => {
    if (!window.confirm('确定要取消这个订单吗？')) {
      return;
    }
    
    setLoading(true);
    try {
      await orderApi.cancel(orderId, auth.token);
      setMessage('订单已取消');
      await loadOrders();
      await loadEvents();
    } catch (err) {
      setMessage(`取消失败: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handlePay = async () => {
    if (!selectedOrder) return;
    
    setLoading(true);
    try {
      await orderApi.pay(selectedOrder.id, paymentMethod, `${paymentMethod.toUpperCase()}-${Date.now()}`, auth.token);
      setMessage('支付成功！请等待拼团成功');
      setShowPaymentModal(false);
      setSelectedOrder(null);
      await loadOrders();
      await loadEvents();
    } catch (err) {
      setMessage(`支付失败: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleChangePassword = async () => {
    if (!auth) {
      setAccountMessage('请先登录');
      return;
    }
    if (!currentPasswordInput) {
      setAccountMessage('请输入当前密码');
      return;
    }
    if (newPasswordInput !== confirmPasswordInput) {
      setAccountMessage('新密码与确认密码不一致');
      return;
    }
    if (newPasswordInput.length < 6) {
      setAccountMessage('新密码至少需要 6 个字符');
      return;
    }

    setPasswordLoading(true);
    setAccountMessage('');

    try {
      await userApi.changePassword(currentPasswordInput, newPasswordInput, auth.token);
      setAccountMessage('密码修改成功');
      setCurrentPasswordInput('');
      setNewPasswordInput('');
      setConfirmPasswordInput('');
      setShowPasswordModal(false);
    } catch (err) {
      setAccountMessage(`修改失败: ${err.message}`);
    } finally {
      setPasswordLoading(false);
    }
  };

  const getProgress = (event) => {
    return Math.min((event.current_qty / event.required_qty) * 100, 100);
  };

  const getTimeRemaining = (endAt) => {
    const end = new Date(endAt);
    const now = new Date();
    const diff = end - now;
    
    if (diff < 0) return '已结束';
    
    const hours = Math.floor(diff / (1000 * 60 * 60));
    const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
    
    if (hours > 24) {
      const days = Math.floor(hours / 24);
      return `${days}天`;
    }
    
    return `${hours}时${minutes}分`;
  };

  // 获取订单状态显示信息
  const getOrderStatusInfo = (order) => {
    const status = order.status;
    // 检查是否已支付（有支付渠道信息说明已支付）
    const isPaid = order.pay_channel || order.pay_reference;
    
    const statusMap = {
      '待支付': { color: 'yellow', text: '待支付', showPay: true, showCancel: true },
      '待成团': { 
        color: isPaid ? 'cyan' : 'yellow', 
        text: isPaid ? '已支付，待成团' : '待成团', 
        showPay: !isPaid,  // 只有未支付才显示支付按钮
        showCancel: !isPaid  // 只有未支付才显示取消按钮
      },
      '已成团': { color: 'green', text: '已成团', showPay: false, showCancel: false },
      '待取件': { color: 'cyan', text: '待取件', showPay: false, showCancel: false },
      '已取件': { color: 'cyan', text: '已取件', showPay: false, showCancel: false },
      '交易成功': { color: 'green', text: '交易成功', showPay: false, showCancel: false },
      '已取消': { color: 'red', text: '已取消', showPay: false, showCancel: false },
    };
    return statusMap[status] || { color: 'yellow', text: status, showPay: false, showCancel: false };
  };

  // 打开订单详情
  const handleShowOrderDetail = (order) => {
    setSelectedOrderDetail(order);
    setShowOrderDetail(true);
  };

  // 确认取件
  const handleConfirmPickup = async (order) => {
    if (!order.pickup || !order.pickup.qrcode) {
      setMessage('取货码不存在');
      return;
    }

    setLoading(true);
    try {
      await orderApi.confirmPickup(order.id, order.pickup.qrcode, auth.token);
      setMessage('取件成功');
      setShowOrderDetail(false);
      await loadOrders(); // 重新加载订单列表
    } catch (err) {
      setMessage(`取件失败: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-white p-8">
      {/* Header */}
      <header className="mb-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="font-black text-4xl uppercase mb-2">社区拼单</h1>
            <p className="text-sm font-bold">优质商品 · 实惠价格</p>
          </div>
          <div className="flex items-center gap-4">
            {auth ? (
              <>
                <div className={`px-4 py-3 ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowSm} bg-white font-bold flex items-center gap-2`}>
                  <User size={20} />
                  {auth.phone}
                </div>
                <BrutButton
                  variant="secondary"
                  onClick={() => {
                    setAccountMessage('');
                    setCurrentPasswordInput('');
                    setNewPasswordInput('');
                    setConfirmPasswordInput('');
                    setShowPasswordModal(true);
                  }}
                  className="py-2 px-4"
                >
                  <Lock size={16} className="inline mr-2" />
                  修改密码
                </BrutButton>
                <BrutButton
                  variant="secondary"
                  onClick={() => {
                    setAuth(null);
                    setAccountMessage('');
                    setCurrentPasswordInput('');
                    setNewPasswordInput('');
                    setConfirmPasswordInput('');
                    setShowPasswordModal(false);
                  }}
                  className="py-2 px-4"
                >
                  <LogOut size={16} className="inline mr-2" />
                  登出
                </BrutButton>
              </>
            ) : (
              <BrutButton onClick={() => setShowLoginModal(true)} className="py-2 px-4">
                <User size={16} className="inline mr-2" />
                登录/注册
              </BrutButton>
            )}
          </div>
        </div>
      </header>

      {/* Navigation - 只在登录后显示 */}
      {auth && (
        <div className="flex gap-4 mb-8">
          <BrutButton 
            variant={activeTab === 'products' ? 'primary' : 'secondary'}
            onClick={() => setActiveTab('products')}
          >
            <ShoppingCart size={16} className="inline mr-2" />
            所有商品浏览
          </BrutButton>
          <BrutButton 
            variant={activeTab === 'events' ? 'primary' : 'secondary'}
            onClick={() => setActiveTab('events')}
          >
            <Package size={16} className="inline mr-2" />
            热门拼单
          </BrutButton>
          <BrutButton 
            variant={activeTab === 'orders' ? 'primary' : 'secondary'}
            onClick={() => setActiveTab('orders')}
          >
            <Package size={16} className="inline mr-2" />
            我的订单
          </BrutButton>
        </div>
      )}

      <div className="grid grid-cols-3 gap-6">
        {/* Products Browse - 商品浏览 */}
        {auth && activeTab === 'products' && (
          <div className="col-span-3">
            <Panel title="所有商品浏览" headerColor={TOKENS.accentCyan} actions={
            <div className="flex items-center gap-2">
              <select
                value={selectedProductCategory || ''}
                onChange={(e) => setSelectedProductCategory(e.target.value ? parseInt(e.target.value) : null)}
                className={`px-3 py-2 ${TOKENS.borderThin} ${TOKENS.radius} font-bold text-sm bg-white`}
              >
                <option value="">全部品类</option>
                {categories.map(cat => (
                  <option key={cat.id} value={cat.id}>{cat.name}</option>
                ))}
              </select>
              <BrutTag color="cyan">
                {products.length} 个商品
              </BrutTag>
            </div>
          }>
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
              {products.map(product => {
                // 查找该商品的拼团活动
                const productEvent = allEvents.find(e => e.product?.id === product.id);
                const hasEvent = !!productEvent;
                const isFull = productEvent && productEvent.current_qty >= productEvent.required_qty;
                
                return (
                  <BrutCard key={product.id} className="hover:shadow-lg transition-shadow">
                    <div className="flex flex-col h-full">
                      <div className="flex-1">
                        <h4 className="font-bold text-sm mb-2 line-clamp-2">{product.name}</h4>
                        <div className="flex items-baseline gap-2 mb-2">
                          <span className="text-xl font-black font-mono text-red-600">
                            ¥{product.group_price}
                          </span>
                          <span className="text-xs line-through text-gray-500">
                            ¥{product.price}
                          </span>
                        </div>
                        {hasEvent && (
                          <div className="text-xs mb-2">
                            {isFull ? (
                              <BrutTag color="gray" className="text-xs">已满团</BrutTag>
                            ) : (
                              <BrutTag color="green" className="text-xs">
                                还差 {productEvent.required_qty - productEvent.current_qty} 人
                              </BrutTag>
                            )}
                          </div>
                        )}
                      </div>
                      <BrutButton
                        onClick={() => {
                          if (!auth) {
                            setMessage('请先登录');
                            setShowLoginModal(true);
                            return;
                          }
                          if (hasEvent && !isFull) {
                            handleJoin(productEvent);
                          } else if (hasEvent && isFull) {
                            setMessage('该商品活动已满团');
                          } else {
                            setMessage('该商品暂无拼团活动');
                          }
                        }}
                        disabled={!hasEvent || isFull}
                        variant={hasEvent && !isFull ? 'primary' : 'secondary'}
                        className="w-full py-1 text-xs"
                      >
                        {!hasEvent ? '暂无活动' : isFull ? '已满团' : '立即参团'}
                      </BrutButton>
                    </div>
                  </BrutCard>
                );
              })}
              {products.length === 0 && (
                <div className="col-span-full text-center py-8 text-gray-500">
                  暂无商品
                </div>
              )}
            </div>
          </Panel>
        </div>
        )}

        {/* Events List */}
        {(!auth || activeTab === 'events') && (
          <div className="col-span-3">
            <Panel title="热门拼单" actions={
            <div className="flex items-center gap-2">
              <select
                value={selectedCategory || ''}
                onChange={(e) => setSelectedCategory(e.target.value ? parseInt(e.target.value) : null)}
                className={`px-3 py-2 ${TOKENS.borderThin} ${TOKENS.radius} font-bold text-sm bg-white`}
              >
                <option value="">全部品类</option>
                {categories.map(cat => (
                  <option key={cat.id} value={cat.id}>{cat.name}</option>
                ))}
              </select>
              <BrutTag color="yellow">
                {events.length} 个活动
              </BrutTag>
            </div>
          }>
            <div className="grid grid-cols-1 gap-4">
              {(auth ? events : events.slice(0, 10)).map(event => (
                <BrutCard key={event.id}>
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex-1">
                      <h3 className="font-black text-xl mb-2">{event.product?.name || '未知商品'}</h3>
                      <div className="flex items-center gap-2 mb-2">
                        {event.current_qty >= event.required_qty ? (
                          <BrutTag color="green">
                            已满团
                          </BrutTag>
                        ) : (
                          <BrutTag color={(event.required_qty - event.current_qty) < 5 ? 'red' : 'green'}>
                            剩余 {Math.max(0, event.required_qty - event.current_qty)} 份
                          </BrutTag>
                        )}
                        <span className="font-mono text-sm">
                          <Clock size={14} className="inline mr-1" />
                          {getTimeRemaining(event.end_at)}
                        </span>
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-3xl font-black font-mono mb-1">
                        ¥{event.product?.group_price || 0}
                      </div>
                      <div className="text-sm line-through text-gray-500">
                        ¥{event.product?.price || 0}
                      </div>
                    </div>
                  </div>

                  <div className="mb-4">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-sm font-bold">拼团进度</span>
                      <span className="font-mono text-sm font-bold">
                        {event.current_qty}/{event.required_qty}
                      </span>
                    </div>
                    <div className={`h-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-white overflow-hidden`}>
                      <div
                        className="h-full bg-black transition-all"
                        style={{ width: `${getProgress(event)}%` }}
                      />
                    </div>
                  </div>

                  <div className="flex items-center justify-between">
                    <div className="text-sm">
                      <span className="font-bold">团长: </span>
                      {event.leader?.nickname || `ID ${event.leader?.id || event.leader_id}`}
                    </div>
                    <BrutButton
                      onClick={() => {
                        if (!auth) {
                          setMessage('请先登录');
                          setShowLoginModal(true);
                          return;
                        }
                        handleJoin(event);
                      }}
                      disabled={event.current_qty >= event.required_qty}
                      className="py-2 px-4 text-xs"
                    >
                      {event.current_qty >= event.required_qty ? '已满团' : '立即参团'}
                      <ChevronRight size={14} className="inline ml-1" />
                    </BrutButton>
                  </div>
                </BrutCard>
              ))}
              {events.length === 0 && (
                <div className="text-center py-8 text-gray-500">
                  暂无活动
                </div>
              )}
            </div>
          </Panel>
        </div>
        )}

        {/* My Orders Panel */}
        {auth && activeTab === 'orders' && (
          <div className="col-span-3">
            <Panel title="我的订单" headerColor={TOKENS.accentGreen}>
              <div className="space-y-3">
                {orders.map(order => {
                  const statusInfo = getOrderStatusInfo(order);
                  return (
                    <div 
                      key={order.id} 
                      className={`p-3 ${TOKENS.borderThin} ${TOKENS.radius} cursor-pointer hover:bg-gray-50 transition-colors`}
                      onClick={() => handleShowOrderDetail(order)}
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span className="font-bold text-sm">订单 #{order.id}</span>
                        <div className="flex items-center gap-2">
                          <BrutTag color={statusInfo.color}>
                            {statusInfo.text}
                          </BrutTag>
                          <ChevronRight size={16} className="text-gray-400" />
                        </div>
                      </div>
                      <div className="font-mono text-lg font-black mb-2">
                        ¥{order.total_amount}
                      </div>
                      
                      {/* 待成团状态：显示支付和取消按钮（仅未支付） */}
                      {statusInfo.showPay && statusInfo.showCancel && (
                        <div className="flex gap-2" onClick={(e) => e.stopPropagation()}>
                          <BrutButton
                            variant="success"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleShowPayment(order);
                            }}
                            className="flex-1 py-2 text-xs"
                          >
                            立即支付
                          </BrutButton>
                          <BrutButton
                            variant="secondary"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleCancelOrder(order.id);
                            }}
                            className="flex-1 py-2 text-xs"
                            disabled={loading}
                          >
                            取消订单
                          </BrutButton>
                        </div>
                      )}
                      
                      {/* 已支付待成团状态 */}
                      {order.status === '待成团' && (order.pay_channel || order.pay_reference) && (
                        <div className="text-cyan-600 font-bold text-sm">
                          ✓ 已支付，等待成团 ({order.event?.current_qty || 0}/{order.event?.required_qty || 0})
                        </div>
                      )}
                      
                      {/* 已成团状态 */}
                      {order.status === '已成团' && (
                        <div className="text-green-600 font-bold text-sm">
                          ✓ 拼团成功，等待取货
                        </div>
                      )}
                      
                      {/* 待取件状态 */}
                      {order.status === '待取件' && (
                        <div className="text-cyan-600 font-bold text-sm">
                          <Package size={14} className="inline mr-1" />
                          商品已到达自提点
                        </div>
                      )}
                      
                      {/* 已取件状态 */}
                      {order.status === '已取件' && (
                        <div className="text-cyan-600 font-bold text-sm">
                          ✓ 已取件
                        </div>
                      )}
                      
                      {/* 交易成功状态 */}
                      {order.status === '交易成功' && (
                        <div className="text-green-600 font-bold text-sm">
                          ✓ 交易完成
                        </div>
                      )}
                      
                      {/* 已取消状态 */}
                      {order.status === '已取消' && (
                        <div className="text-gray-500 font-bold text-sm">
                          已取消
                        </div>
                      )}
                    </div>
                  );
                })}
                {orders.length === 0 && (
                  <div className="text-center py-4 text-gray-500 text-sm">
                    暂无订单
                  </div>
                )}
              </div>
            </Panel>
          </div>
        )}
      </div>

      {/* 底部辅助链接 - 未登录时显示 */}
      {!auth && (
        <div className="mt-8 text-center">
          <div className="flex gap-4 justify-center">
            <BrutButton variant="secondary" onClick={() => window.location.href = '/leader'}>
              团长中心
            </BrutButton>
            <BrutButton variant="secondary" onClick={() => window.location.href = '/admin'}>
              管理后台
            </BrutButton>
          </div>
        </div>
      )}

      {/* Login/Register Modal */}
      {showLoginModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className={`bg-white ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowLg} max-w-md w-full p-6`}>
            <div className="flex justify-between items-center mb-4">
              <h2 className="font-black text-2xl uppercase">登录/注册</h2>
              <button onClick={() => { setShowLoginModal(false); setMessage(''); }} className="text-2xl font-bold">×</button>
            </div>
            
            <BrutInput
              label="手机号"
              value={phone}
              onChange={setPhone}
              placeholder="请输入手机号"
            />
            <BrutInput
              label="密码"
              type="password"
              value={password}
              onChange={setPassword}
              placeholder="请输入密码"
            />
            
            <div className="flex gap-2 mb-4">
              <BrutButton 
                onClick={() => {
                  handleLogin();
                  if (!message || message.includes('成功')) {
                    setTimeout(() => setShowLoginModal(false), 500);
                  }
                }} 
                disabled={loading} 
                className="flex-1"
              >
                登录
              </BrutButton>
              <BrutButton 
                variant="secondary" 
                onClick={() => {
                  handleRegister();
                }} 
                disabled={loading} 
                className="flex-1"
              >
                注册
              </BrutButton>
            </div>
            
            {message && (
              <div className={`p-3 ${TOKENS.borderThin} ${TOKENS.radius} ${
                message.includes('成功') ? 'bg-green-100' : 'bg-yellow-100'
              } text-sm font-bold`}>
                {message}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Join Modal */}
      {showJoinModal && joinEvent && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className={`bg-white ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowLg} max-w-md w-full p-6`}>
            <h2 className="font-black text-2xl uppercase mb-4">参团信息确认</h2>
            <div className={`mb-4 p-4 ${TOKENS.borderThin} ${TOKENS.radius} bg-gray-50`}>
              <div className="font-bold text-lg mb-2">{joinEvent.product?.name || '未知商品'}</div>
              <div className="text-sm text-gray-600 flex flex-col gap-1">
                <span>拼团价：¥{joinEvent.product?.group_price || 0}</span>
                <span>每人限购：{joinEvent.limit_per_user} 份</span>
                <span>当前进度：{joinEvent.current_qty}/{joinEvent.required_qty}</span>
              </div>
            </div>

            <BrutInput
              label="购买数量"
              type="number"
              value={joinQty}
              onChange={(val) => setJoinQty(clampJoinQty(val))}
              placeholder="请输入购买数量"
            />
            {joinEvent && (
              <div className="text-xs text-gray-500 mb-4">
                最多可购 {maxJoinQty} 份
              </div>
            )}

            <div className="mb-4">
              <label className="block font-bold text-sm uppercase mb-2">选择自提点</label>
              {joinLoading ? (
                <div className="text-sm text-gray-500">加载中...</div>
              ) : (
                <div className="space-y-2">
                  {pickupOptions.length === 0 ? (
                    <div className="text-sm text-gray-500">暂无可用自提点</div>
                  ) : (
                    pickupOptions.map((point) => (
                      <label
                        key={point.id}
                        className={`flex items-start gap-3 p-3 ${TOKENS.borderThin} ${TOKENS.radius} cursor-pointer hover:bg-gray-50 ${joinPickup === point.id ? 'bg-green-50 border-green-600' : ''}`}
                      >
                        <input
                          type="radio"
                          name="pickup-point"
                          value={point.id}
                          checked={joinPickup === point.id}
                          onChange={() => setJoinPickup(point.id)}
                          className="mt-1"
                        />
                        <div className="flex-1">
                          <div className="font-bold">{point.name}</div>
                          <div className="text-xs text-gray-600">{point.address}</div>
                          {point.contact && (
                            <div className="text-xs text-gray-500 mt-1">联系方式：{point.contact}</div>
                          )}
                        </div>
                      </label>
                    ))
                  )}
                </div>
              )}
            </div>

            {joinError && (
              <div className={`mb-4 p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-yellow-100 text-sm font-bold`}>
                {joinError}
              </div>
            )}

            <div className="flex gap-3">
              <BrutButton
                variant="secondary"
                onClick={() => {
                  setShowJoinModal(false);
                  setJoinEvent(null);
                  setJoinError('');
                  setPickupOptions([]);
                  setJoinQty(1);
                  setJoinPickup(null);
                }}
                className="flex-1"
                disabled={joinLoading}
              >
                取消
              </BrutButton>
              <BrutButton
                onClick={handleConfirmJoin}
                className="flex-1"
                disabled={joinLoading}
              >
                {joinLoading ? '提交中...' : '确认参团'}
              </BrutButton>
            </div>
          </div>
        </div>
      )}

      {/* Payment Modal */}
      {showPaymentModal && selectedOrder && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className={`bg-white ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowLg} max-w-md w-full p-6`}>
            <h2 className="font-black text-2xl uppercase mb-4">确认支付</h2>
            
            {/* Order Info */}
            <div className={`p-4 mb-4 ${TOKENS.borderThin} ${TOKENS.radius} bg-gray-50`}>
              <div className="flex justify-between mb-2">
                <span className="font-bold">订单号:</span>
                <span className="font-mono">#{selectedOrder.id}</span>
              </div>
              <div className="flex justify-between mb-2">
                <span className="font-bold">订单金额:</span>
                <span className="font-black text-xl text-red-600">¥{selectedOrder.total_amount}</span>
              </div>
            </div>

            {/* Payment Method */}
            <div className="mb-4">
              <label className="block font-bold text-sm uppercase mb-2">支付方式</label>
              <div className="space-y-2">
                <label className={`flex items-center p-3 ${TOKENS.borderThin} ${TOKENS.radius} cursor-pointer hover:bg-gray-50 ${paymentMethod === 'wechat' ? 'bg-green-50 border-green-600' : ''}`}>
                  <input
                    type="radio"
                    name="payment"
                    value="wechat"
                    checked={paymentMethod === 'wechat'}
                    onChange={(e) => setPaymentMethod(e.target.value)}
                    className="mr-3"
                  />
                  <div className="flex-1">
                    <div className="font-bold">微信支付</div>
                    <div className="text-xs text-gray-600">快捷安全</div>
                  </div>
                  <div className="text-2xl">💚</div>
                </label>

                <label className={`flex items-center p-3 ${TOKENS.borderThin} ${TOKENS.radius} cursor-pointer hover:bg-gray-50 ${paymentMethod === 'alipay' ? 'bg-blue-50 border-blue-600' : ''}`}>
                  <input
                    type="radio"
                    name="payment"
                    value="alipay"
                    checked={paymentMethod === 'alipay'}
                    onChange={(e) => setPaymentMethod(e.target.value)}
                    className="mr-3"
                  />
                  <div className="flex-1">
                    <div className="font-bold">支付宝</div>
                    <div className="text-xs text-gray-600">便捷支付</div>
                  </div>
                  <div className="text-2xl">💙</div>
                </label>

                <label className={`flex items-center p-3 ${TOKENS.borderThin} ${TOKENS.radius} cursor-pointer hover:bg-gray-50 ${paymentMethod === 'balance' ? 'bg-yellow-50 border-yellow-600' : ''}`}>
                  <input
                    type="radio"
                    name="payment"
                    value="balance"
                    checked={paymentMethod === 'balance'}
                    onChange={(e) => setPaymentMethod(e.target.value)}
                    className="mr-3"
                  />
                  <div className="flex-1">
                    <div className="font-bold">余额支付</div>
                    <div className="text-xs text-gray-600">账户余额</div>
                  </div>
                  <div className="text-2xl">💰</div>
                </label>
              </div>
            </div>

            {/* Actions */}
            <div className="flex gap-3">
              <BrutButton
                variant="secondary"
                onClick={() => {
                  setShowPaymentModal(false);
                  setSelectedOrder(null);
                }}
                className="flex-1"
                disabled={loading}
              >
                取消
              </BrutButton>
              <BrutButton
                onClick={handlePay}
                className="flex-1"
                disabled={loading}
              >
                {loading ? '支付中...' : `确认支付 ¥${selectedOrder.total_amount}`}
              </BrutButton>
            </div>

            {/* Success Message */}
            {message && message.includes('成功') && (
              <div className={`mt-4 p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-green-100 text-center`}>
                <div className="font-black text-green-700 mb-2">✓ {message}</div>
                <div className="text-sm text-gray-600">
                  拼团达成后将自动发货
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Password Modal */}
      {showPasswordModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className={`bg-white ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowLg} max-w-md w-full p-6`}>
            <h2 className="font-black text-2xl uppercase mb-4">修改密码</h2>

            <BrutInput
              label="当前密码"
              type="password"
              value={currentPasswordInput}
              onChange={setCurrentPasswordInput}
              placeholder="请输入当前密码"
            />
            <BrutInput
              label="新密码"
              type="password"
              value={newPasswordInput}
              onChange={setNewPasswordInput}
              placeholder="请输入新密码"
            />
            <BrutInput
              label="确认新密码"
              type="password"
              value={confirmPasswordInput}
              onChange={setConfirmPasswordInput}
              placeholder="请再次输入新密码"
            />

            {accountMessage && (
              <div className={`mb-4 p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-yellow-100 text-sm font-bold`}>
                {accountMessage}
              </div>
            )}

            <div className="flex gap-3">
              <BrutButton
                variant="secondary"
                onClick={() => {
                  setShowPasswordModal(false);
                  setAccountMessage('');
                  setCurrentPasswordInput('');
                  setNewPasswordInput('');
                  setConfirmPasswordInput('');
                }}
                className="flex-1"
                disabled={passwordLoading}
              >
                取消
              </BrutButton>
              <BrutButton
                onClick={handleChangePassword}
                className="flex-1"
                disabled={passwordLoading}
              >
                {passwordLoading ? '提交中...' : '确认修改'}
              </BrutButton>
            </div>
          </div>
        </div>
      )}

      {/* Order Detail Modal */}
      {showOrderDetail && selectedOrderDetail && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className={`bg-white ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowLg} max-w-2xl w-full max-h-[90vh] overflow-y-auto`}>
            <div className={`p-6 ${TOKENS.borderThin} border-b-2 border-black flex items-center justify-between`}>
              <h2 className="font-black text-2xl uppercase">订单详情</h2>
              <button
                onClick={() => setShowOrderDetail(false)}
                className="text-2xl font-bold hover:text-red-600"
              >
                ×
              </button>
            </div>
            
            <div className="p-6 space-y-4">
              {/* 订单基本信息 */}
              <div className={`p-4 ${TOKENS.borderThin} ${TOKENS.radius} bg-gray-50`}>
                <div className="flex items-center justify-between mb-3">
                  <div>
                    <div className="text-xs text-gray-500 mb-1">订单号</div>
                    <div className="font-mono font-black text-lg">#{selectedOrderDetail.id}</div>
                  </div>
                  <BrutTag color={getOrderStatusInfo(selectedOrderDetail).color}>
                    {selectedOrderDetail.status}
                  </BrutTag>
                </div>
                <div className="grid grid-cols-2 gap-3 text-sm">
                  <div>
                    <div className="text-gray-500 mb-1">订单金额</div>
                    <div className="font-mono font-black text-xl">¥{selectedOrderDetail.total_amount}</div>
                  </div>
                  <div>
                    <div className="text-gray-500 mb-1">创建时间</div>
                    <div className="font-mono">{new Date(selectedOrderDetail.created_at).toLocaleString()}</div>
                  </div>
                </div>
              </div>

              {/* 商品信息 */}
              {selectedOrderDetail.items && selectedOrderDetail.items.length > 0 && (
                <div>
                  <h3 className="font-black text-lg mb-2 uppercase">商品清单</h3>
                  <div className="space-y-2">
                    {selectedOrderDetail.items.map((item, idx) => (
                      <div key={idx} className={`p-3 ${TOKENS.borderThin} ${TOKENS.radius}`}>
                        <div className="flex items-center justify-between">
                          <div className="flex-1">
                            <div className="font-bold">{item.product?.name || `商品 #${item.product_id}`}</div>
                            <div className="text-sm text-gray-600">
                              单价: ¥{item.unit_price} × {item.qty}
                            </div>
                          </div>
                          <div className="font-mono font-black text-lg">
                            ¥{item.subtotal}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* 拼团信息 */}
              {selectedOrderDetail.event && (
                <div>
                  <h3 className="font-black text-lg mb-2 uppercase">拼团信息</h3>
                  <div className={`p-4 ${TOKENS.borderThin} ${TOKENS.radius} bg-blue-50`}>
                    <div className="space-y-2 text-sm">
                      <div className="flex justify-between">
                        <span className="text-gray-600">拼团活动</span>
                        <span className="font-bold">#{selectedOrderDetail.event.id}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-gray-600">拼团进度</span>
                        <span className="font-mono font-bold">
                          {selectedOrderDetail.event.current_qty}/{selectedOrderDetail.event.required_qty} 人
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-gray-600">活动状态</span>
                        <span className="font-bold">{selectedOrderDetail.event.status}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-gray-600">截止时间</span>
                        <span className="font-mono">
                          {new Date(selectedOrderDetail.event.end_at).toLocaleString()}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* 自提信息 */}
              {selectedOrderDetail.pickup && selectedOrderDetail.pickup.pickup_point && (
                <div>
                  <h3 className="font-black text-lg mb-2 uppercase">自提信息</h3>
                  <div className={`p-4 ${TOKENS.borderThin} ${TOKENS.radius} bg-green-50`}>
                    <div className="space-y-2 text-sm">
                      <div className="flex items-start gap-2">
                        <Package size={16} className="mt-1 text-gray-600" />
                        <div className="flex-1">
                          <div className="font-bold mb-1">{selectedOrderDetail.pickup.pickup_point.name}</div>
                          <div className="text-gray-600">{selectedOrderDetail.pickup.pickup_point.address}</div>
                        </div>
                      </div>
                      {/* 只有待取件或已取件状态才显示取货码 */}
                      {(selectedOrderDetail.status === '待取件' || selectedOrderDetail.status === '已取件' || selectedOrderDetail.status === '交易成功') && (
                        <div className="flex justify-between items-center pt-2 border-t border-gray-300">
                          <span className="text-gray-600">取货码</span>
                          <span className="font-mono font-black text-lg text-green-600">{selectedOrderDetail.pickup.qrcode}</span>
                        </div>
                      )}
                      {selectedOrderDetail.status === '已成团' && (
                        <div className="pt-2 border-t border-gray-300 text-center text-orange-600 font-bold">
                          等待团长发货后显示取货码
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* 支付信息 */}
              {selectedOrderDetail.pay_channel && (
                <div>
                  <h3 className="font-black text-lg mb-2 uppercase">支付信息</h3>
                  <div className={`p-4 ${TOKENS.borderThin} ${TOKENS.radius}`}>
                    <div className="space-y-2 text-sm">
                      <div className="flex justify-between">
                        <span className="text-gray-600">支付方式</span>
                        <span className="font-bold">
                          {selectedOrderDetail.pay_channel === 'wechat' ? '微信支付' : 
                           selectedOrderDetail.pay_channel === 'alipay' ? '支付宝' : '其他'}
                        </span>
                      </div>
                      {selectedOrderDetail.pay_reference && (
                        <div className="flex justify-between">
                          <span className="text-gray-600">交易单号</span>
                          <span className="font-mono text-xs">{selectedOrderDetail.pay_reference}</span>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* 操作按钮 */}
              <div className="pt-4 space-y-3">
                {/* 待取件状态显示"我已取件"按钮 */}
                {selectedOrderDetail.status === '待取件' && (
                  <BrutButton
                    variant="success"
                    onClick={() => handleConfirmPickup(selectedOrderDetail)}
                    className="w-full"
                    disabled={loading}
                  >
                    <Package size={16} className="inline mr-2" />
                    我已取件
                  </BrutButton>
                )}
                
                {/* 关闭按钮 */}
                <BrutButton
                  variant={selectedOrderDetail.status === '待取件' ? 'secondary' : 'primary'}
                  onClick={() => setShowOrderDetail(false)}
                  className="w-full"
                >
                  关闭
                </BrutButton>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
