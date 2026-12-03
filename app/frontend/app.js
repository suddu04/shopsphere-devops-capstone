const API_URL = "http://localhost:5000";

let cart = [];

async function loadProducts() {
    try {
        const response = await fetch(`${API_URL}/api/products`);

        if (!response.ok) {
            throw new Error("Could not load products");
        }

        const products = await response.json();

        const container = document.getElementById("products");
        container.innerHTML = "";

        products.forEach(product => {
            const card = document.createElement("div");
            card.className = "product";

            const name = document.createElement("h3");
            name.textContent = product.name;

            const price = document.createElement("p");
            price.textContent = `Price: ₹${product.price}`;

            const stock = document.createElement("p");
            stock.textContent = `Stock: ${product.stock}`;

            const button = document.createElement("button");
            button.textContent = "Add to Cart";
            button.onclick = () => addToCart(product);

            card.append(name, price, stock, button);
            container.appendChild(card);
        });
    } catch (error) {
        document.getElementById("message").textContent = error.message;
    }
}

function addToCart(product) {
    const existing = cart.find(item => item.product_id === product.id);

    if (existing) {
        existing.quantity++;
    } else {
        cart.push({
            product_id: product.id,
            name: product.name,
            price: product.price,
            quantity: 1
        });
    }

    updateCart();
}

function updateCart() {
    document.getElementById("cart-count").textContent =
        cart.reduce((sum, item) => sum + item.quantity, 0);

    const container = document.getElementById("cart-items");
    container.innerHTML = "";

    cart.forEach(item => {
        const row = document.createElement("p");
        row.textContent =
            `${item.name} x ${item.quantity} = ₹${item.price * item.quantity}`;
        container.appendChild(row);
    });
}

function viewCart() {
    document.getElementById("cart-section").scrollIntoView({
        behavior: "smooth"
    });
}

async function placeOrder() {
    if (cart.length === 0) {
        alert("Your cart is empty!");
        return;
    }

    try {
        for (const item of cart) {
            const response = await fetch(`${API_URL}/api/orders`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    product_id: item.product_id,
                    quantity: item.quantity
                })
            });

            if (!response.ok) {
                throw new Error("Order could not be placed");
            }
        }

        alert("Order placed successfully!");
        cart = [];
        updateCart();
        loadProducts();

    } catch (error) {
        alert(error.message);
    }
}

loadProducts();